import asyncio
import math
import datetime
import struct
import aiofiles
from bleak import BleakClient, BleakScanner
from bleak.backends.characteristic import BleakGATTCharacteristic
import logging
from logging.handlers import RotatingFileHandler
import queue
import memory_profiler
from memory_profiler import profile
import psutil
import os
import contextlib

try:
    from bleak.backends.winrt.util import allow_sta
    # tell Bleak we are using a graphical user interface that has been properly
    # configured to work with asyncio
    allow_sta()
except ImportError:
    # other OSes and older versions of Bleak will raise ImportError which we
    # can safely ignore
    pass

# UUID constants
SENSOR_SERVICE_UUID = "350a1b80-cf4b-11e1-ac36-0002a5d5c51b"
SENSOR_DATA_UUID = "340a1b80-cf4b-11e1-ac36-0002a5d5c51b"
DUMMY_DATA_UUID = "330a1b80-cf4b-11e1-ac36-0002a5d5c51b"
RUN_UUID = "330a1b80-cf4b-11e1-ac36-0002a5d5c51b"
CONTINUOUS_RUN_UUID = "320a1b80-cf4b-11e1-ac36-0002a5d5c51b"
STOP_CMD_UUID = "310a1b80-cf4b-11e1-ac36-0002a5d5c51b"

class Blue:
    def __init__(self):
        self.device = None
        self.executing = False
        self.wait = False
        self.stop = False
        self.cont = False
        self.first = False
        self.copy = False
        self.filename_raw = ""
        self.filename_cur = ""
        
        self.total_received = 0
        self.volt_datapoints = 0
        self.number_of_datapoints = 0

        self.pga_gain = None
        self.rtia = None
        self.rtia_og = 0
        self.V1 = None
        self.V2 = None
        self.V_step = None
        self.pga_gain_og = 1.5
        self.freq = None
        self.amp = None

        self.vref = 1.835
        self.vbias = 1.11

        self.data_queue = asyncio.Queue()
        self.results_queue = queue.Queue(100)
        self.temp_prev = []
        self.cur_temp = []
        self.packet_number = 0
        self.prev_packet_number = 0

        self.start_time = 0

        # self.connection_lock = asyncio.Lock()
        self.connection_timeout = 100000

        self.memory_usage = []
        self.process = psutil.Process(os.getpid())

        self.setup_logging()

    def setup_logging(self):
        self.logger = logging.getLogger('Blue')
        self.logger.setLevel(logging.DEBUG)
        c_handler = logging.StreamHandler()
        f_handler = RotatingFileHandler('blue.log', maxBytes=10*1024*1024, backupCount=5)
        c_handler.setLevel(logging.WARNING)
        f_handler.setLevel(logging.DEBUG)
        c_format = logging.Formatter('%(name)s - %(levelname)s - %(message)s')
        f_format = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        c_handler.setFormatter(c_format)
        f_handler.setFormatter(f_format)
        self.logger.addHandler(c_handler)
        self.logger.addHandler(f_handler)

    async def seek(self):
        self.logger.debug("Connecting to the device...")
        while True:
            try:
                self.device = await self.connect()
                self.logger.info(f"Connected to device: {self.device}")
                return
            except Exception as e:
                self.logger.error(f"Error while connecting: {e}")
                await asyncio.sleep(5)

    async def connect(self):
        # async with self.connection_lock:
        '''while True:
            devices = await BleakScanner.discover() 
            for device in devices:
                if device.name == "BlueNRG":
                    return device  '''
        while True:
            print(f"Scanning for BlueNRG")
            device = await BleakScanner.find_device_by_name("BlueNRG")
            if device:
                return device
            await asyncio.sleep(5)
    
    def determine_gain_code(self, raw_gain):
        gain_dict = {1: 0, 1.5: 1, 2: 2, 4: 3, 9: 4}
        return gain_dict.get(raw_gain, None)

    def determine_rtia(self, rtia):
        rtia_dict = {
            200: 1, 1000: 2, 2000: 3, 3000: 4, 4000: 5, 6000: 6, 8000: 7,
            10000: 8, 12000: 9, 16000: 10, 20000: 11, 24000: 12, 30000: 13,
            32000: 14, 40000: 15, 48000: 16, 64000: 17, 85000: 18, 96000: 19,
            100000: 20, 120000: 21, 128000: 22, 160000: 23, 196000: 24, 256000: 25,
            512000: 26
        }
        return rtia_dict.get(rtia, None)

    def generate_filenames(self):
        self.logger.debug("Generating filenames")
        base_path = "Output_Swift"
        file_extension = "csv"
        timestamp = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
        filename_template = f"{base_path}/{self.pga_gain}_{self.rtia_og}_{{}}_data_{timestamp}.{file_extension}"
        self.filename_cur = filename_template.format("current")
        self.filename_raw = filename_template.format("raw")
        self.logger.info(f"filename_cur: {self.filename_cur}")
        self.logger.info(f"filename_raw: {self.filename_raw}")

    async def write_to_file(self, filename, data):
        # self.logger.debug(f"Writing to file: {filename}")
        async with aiofiles.open(filename, 'a', newline='') as file:
            await file.write('\n'.join(map(str, data)))
            await file.write('\n')

    async def notification_handler(self, characteristic: BleakGATTCharacteristic, data: bytearray):
        self.logger.debug(f"Notification received. Characteristic: {characteristic.uuid}, Data: {data.hex()}")
        await self.data_queue.put(data)

    async def process_data(self):
        self.logger.debug("Starting process_data")
        while self.executing:
            try:
                data = await self.data_queue.get()
                self.logger.debug("Data received to process")
                data_length = len(data)
                self.number_of_datapoints = math.floor(data_length / 2)
                # self.logger.debug(f"number_of_datapoints: {self.number_of_datapoints}")
                data_tuple = struct.unpack('<' + 'H' * self.number_of_datapoints, data)
                await self.process_sensor_data(data, data_tuple)
            except asyncio.TimeoutError:
                self.logger.debug("No data received, continue waiting...")
                continue
            except asyncio.CancelledError:
                self.logger.error("Task was cancelled")
                break
            except Exception as e:
                self.logger.error(f"Error processing data: {e}")
        self.logger.debug("Exiting process_data")
    
    async def process_sensor_data(self, data, data_tuple):
        self.packet_number = data_tuple[0]
        self.logger.info(f"packet_number: {self.packet_number}")
        self.check_copy(data_tuple)
        first_element = struct.unpack('B', data[2:3])[0]
        second_element = struct.unpack('B', data[3:4])[0]
        if first_element == 42 and second_element == 42 and not self.copy:
            self.volt_datapoints = data_tuple[2]
            self.total_received = 0

        if self.total_received == 0:
            self.generate_filenames()
            self.cur_temp = []

        if not self.copy:
            self.total_received += self.number_of_datapoints
        
        if self.volt_datapoints == 0:
            self.logger.debug("miscount")

        # self.disconnect = False

        if not self.copy and self.volt_datapoints != 0:
            await self.write_to_file(self.filename_raw, data_tuple)
            transformed_data = self.transform_data(data_tuple)
            await self.write_to_file(self.filename_cur, transformed_data)
            await asyncio.sleep(0.5)

        self.logger.info(f"total_received: {self.total_received}")
        self.logger.info(f"volt_datapoints: {self.volt_datapoints}")

        if (self.volt_datapoints + 122 > self.total_received >= self.volt_datapoints or 
            self.total_received >= self.num) and self.volt_datapoints > 0:
            self.logger.debug("Finished receiving")
            print("Finished receiving")
            self.total_received = 0
            self.volt_datapoints = 0
            cur_t = asyncio.get_event_loop().time()
            temp_table = [cur_t, self.V1, self.V2, self.V_step, self.cur_temp]

            if not self.cont or self.stop:
                self.executing = False

            self.results_queue.put(temp_table, False, None)
            end_time = asyncio.get_event_loop().time()
            total = end_time - self.start_time
            self.logger.debug(f"time: {total}")

        else:
            if self.number_of_datapoints > 122 or self.total_received > self.volt_datapoints + 122:
                self.cur_temp = []
                self.volt_datapoints = 0

                if not self.cont or self.stop:
                    self.executing = False

        self.disconnect = False
    
    def check_copy(self, data_tuple):
        self.logger.debug("check_copy")
        self.copy = False
        if not self.disconnect and self.volt_datapoints != 0:
            if self.packet_number == self.prev_packet_number:
                self.logger.debug("copy")
                self.copy = True
        if self.disconnect:
            self.prev_packet_number = self.packet_number
        '''if not self.disconnect and self.volt_datapoints != 0:
            if data_tuple == self.temp_prev:
                self.logger.debug("copy")
                self.copy = True
        if self.disconnect:
            self.temp_prev = data_tuple'''
    
    def transform_data(self, data_tuple):
        self.logger.debug("transform_data")
        transformed_results = []
        for value in data_tuple[1:]:
            transformed_result = ((float(int(value) - 32768) / 32768) * (self.vref / self.pga_gain_og) / self.rtia_og) * 1e6  # uA
            transformed_results.append(transformed_result)  # Record all the transformed results in a table
            self.cur_temp.append(transformed_result)
        return transformed_results

    async def run_cmd(self, Vv1: int, Vv2: int, Vvp: int, I_max: int, new_freq: int, new_amp: int, is_forever):
        self.logger.debug("Run")

        self.start_time = asyncio.get_event_loop().time()

        # Record memory usage at the start of run_cmd
        mem_before = self.process.memory_info().rss / 1024 / 1024  # Convert to MB
        self.memory_usage.append(("Start run_cmd", mem_before))

        self.executing = True
        self.wait = True
        self.stop = False
        self.disconnect = False
        self.first = True
        self.copy = False
        self.temp_prev = []

        self.V1 = abs(Vv1)
        self.V2 = abs(Vv2)
        self.V_step = Vvp
        self.rtia_og = I_max
        self.logger.debug(f"Rtia: {self.rtia_og}")
        self.rtia = self.determine_rtia(I_max) # to change
        self.pga_gain = self.determine_gain_code(self.pga_gain_og)
        self.freq = new_freq
        self.amp = new_amp
        self.cont = is_forever

        self.num = int(2 * abs(self.V2 - self.V1) / self.V_step)

        param = [self.V1, self.V2, self.V_step, self.pga_gain, self.rtia, self.freq, self.amp]
        self.logger.info(f"param: {param}")

        parameters = bytearray()
        for value in param:
            parameters.extend((value & 0xFF, (value >> 8) & 0xFF))

        process_task = None

        while True:
            try:
                self.logger.debug("In True")
                async with BleakClient(self.device) as client: # type: ignore

                    self.logger.debug("hey, connected")
                    await asyncio.sleep(1)

                    self.logger.debug("start_notify 1")
                    await client.start_notify(SENSOR_DATA_UUID, self.notification_handler, keyword='force_indicate')
                    await asyncio.sleep(1)

                    self.logger.debug(f"self.first: {self.first}")
                    
                    if client.is_connected:
                        if self.first or self.cont:
                            if self.cont:
                                self.logger.debug("Writing continuous run command")
                                await client.write_gatt_char(CONTINUOUS_RUN_UUID, parameters, response=True)
                            else:
                                self.logger.debug("Writing run once command")
                                await client.write_gatt_char(RUN_UUID, parameters, response=True)

                            self.logger.debug("Command written, waiting for response")
                            await asyncio.sleep(1)
                    else:
                        pass

                    if process_task is None or process_task.done():
                        process_task = asyncio.create_task(self.process_data())
                    
                    await asyncio.sleep(1)

                    try:
                        while client.is_connected:
                            self.logger.debug("Client is connected, checking status")
                            if not self.executing:
                                self.logger.debug("Not executing, breaking loop 1")
                                break
                            if self.stop:
                                self.logger.debug("Stop pressed")
                                await client.write_gatt_char(STOP_CMD_UUID, b"1", response=True)
                                await asyncio.sleep(20)
                                break

                            current_time = asyncio.get_event_loop().time()
                            if current_time - self.start_time > self.connection_timeout:
                                self.logger.warning("Connection timeout exceeded. Forcing reconnection.")
                                raise asyncio.TimeoutError("Connection timeout")

                            await asyncio.sleep(0.5)
                    finally:
                        # Ensure we always cancel the process_task when the connection is lost or we're done
                        self.logger.debug("Cancelling process_data task")
                        if process_task:
                            process_task.cancel()
                            try:
                                await process_task
                            except asyncio.CancelledError:
                                self.logger.debug("process_data task was cancelled")
                    if self.stop:
                        break
                    if not self.executing:
                        self.logger.debug("Not executing, breaking loop 2")
                        break
                    self.logger.debug("Connection lost. Reconnecting...")
                    self.first = False
                    self.disconnect = True
            except asyncio.TimeoutError:
                self.logger.error("Connection timed out. Attempting to reconnect...")
                await self.reset_connection()
                self.start_time = asyncio.get_event_loop().time()
            except Exception as e:
                self.logger.error(f"Unexpected error in run_cmd: {e}")
                await asyncio.sleep(2)

        self.logger.debug("Exiting run_cmd")
        await self.reset_connection()
        await self.cleanup()
        self.wait = False

        '''mem_after = self.process.memory_info().rss / 1024 / 1024  # Convert to MB
        self.memory_usage.append(("End run_cmd", mem_after))
        self.logger.debug(f"Memory usage: {mem_after - mem_before} MB")
        self.log_memory_usage()'''
    
    def log_memory_usage(self):
        self.logger.debug("Memory Usage Log:")
        for event, usage in self.memory_usage:
            self.logger.debug(f"{event}: {usage:.2f} MB")
        self.memory_usage.clear()
    
    async def cleanup(self):
        self.executing = False
        self.stop = False
        self.disconnect = False
        self.first = True
        self.copy = False

        self.total_received = 0
        self.volt_datapoints = 0
        self.number_of_datapoints = 0
        
        self.data_queue = asyncio.Queue()
        self.results_queue = queue.Queue(100)
        self.temp_prev = []
        self.cur_temp = []

        self.filename_cur = ""
        self.filename_raw = ""
        
        # Force garbage collection
        import gc
        gc.collect()

        self.wait = False
        
        self.logger.debug("Cleanup completed")

    async def reset_connection(self):
        self.logger.debug("Resetting connection")
        try:
            self.device = None
            await asyncio.sleep(1)  # Wait before attempting to reconnect
            await self.seek()
        except Exception as e:
            self.logger.error(f"Error resetting connection: {e}")

    async def stop_cmd(self):
        self.logger.debug("Stop")
        self.executing = False
        self.stop = True
        try:
            async with BleakClient(self.device) as client: # type: ignore
                if client.is_connected:
                    await client.write_gatt_char(STOP_CMD_UUID, b"1", response=True)
        except Exception as e:
            self.logger.error(f"Error in stop_cmd: {e}")

@contextlib.contextmanager
def profile_memory():
    mem_before = memory_profiler.memory_usage()[0]
    yield
    mem_after = memory_profiler.memory_usage()[0]
    print(f"Memory usage increased by {mem_after - mem_before:.2f} MB")

async def main():
    blue = Blue()
    await blue.seek()
    
    Vv1 = 100
    Vv2 = 450
    Vvp = 1
    I_max = 10000
    new_freq = 80
    new_amp = 25
    is_forever = True

    i = 0

    try:
        if is_forever:
            while True:
                i += 1
                print(f"Continuous run. run_cmd {i}")
                await blue.run_cmd(Vv1, Vv2, Vvp, I_max, new_freq, new_amp, False)
                blue.logger.info("Waiting")
                await asyncio.sleep(5)  # Add a short delay between runs
        else:
            await blue.run_cmd(Vv1, Vv2, Vvp, I_max, new_freq, new_amp, is_forever)
    except KeyboardInterrupt:
        print("Program interrupted by user")
    except Exception as e:
        print(f"An error occurred: {e}")
    finally:
        pass
    print("Done")

if __name__ == "__main__":
    asyncio.run(main())

