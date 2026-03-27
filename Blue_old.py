# These are libraries, they have functions in them we can use so we don't have to build everything from scratch.
import asyncio  # This is for the connection. As the io implies, it should let us send and receive.
import csv  # This is to make csv files
import math
import datetime  # To convert datetime
import struct  # This is to decode messages.
import uuid
import aiofiles
from Record import *

import bleak  # This is for the bluetooth low energy connection
from bleak import BleakClient, BleakScanner, BleakError, uuids  # You can import specific functions from the library.
# This way, they are more easily accessible.
import queue  # This is to make a queue
from Calculator import *

# These are the devices's ID's
SENSOR_SERVICE_UUID = "350a1b80-cf4b-11e1-ac36-0002a5d5c51b"
SENSOR_DATA_UUID = "340a1b80-cf4b-11e1-ac36-0002a5d5c51b"
DUMMY_DATA_UUID = "330a1b80-cf4b-11e1-ac36-0002a5d5c51b"
RUN_UUID = "330a1b80-cf4b-11e1-ac36-0002a5d5c51b"
CONTINUOUS_RUN_UUID = "320a1b80-cf4b-11e1-ac36-0002a5d5c51b"
STOP_CMD_UUID = "310a1b80-cf4b-11e1-ac36-0002a5d5c51b"

# Global variables
filename1 = None
filename2 = None
total_received = 0
volt_datapoints = 0
create_file = True


# I am instantiating a class so I can make and play with a connection more easily by making it into an object.
class Blue:
    # Function number one: This is to seek a possible connection and return the information if need be.
    async def connect(self):
        #start_time = asyncio.get_event_loop().time()  # This is so I can keep track of if it's been a while since the last time we've seen BlueNRG
        while True:
            # print(f"Scanning for BlueNRG")
            devices = await BleakScanner.discover()  # Check all the possible Bluetooth connections and give us a list of them
            for device in devices:  # Check every device in the list
                if device.name == "BlueNRG":  # If any of them are called "BlueNRG"

                    # self.execute(self.V1, self.V2, self.V_step, self.gain, self.freq, self.amp) #Go to execute
                    # print("Device found")
                    return device  # Return the address of the BlueNRG
            #current_time = asyncio.get_event_loop().time()  # This will give me the present time
            #if current_time - start_time >= 10:  # If it has been over 10 seconds
            # since we started searching for BlueTooth
            #    return None  # Say we don't have a connection

    # Function number two: This is to generate the file names.
    def generate_filenames(self):
        global filename1  # Declare that we are using the global file_name variable
        global filename2

        f1 = "current"
        f2 = "raw"
        file_extension = "csv"

        # Get the current timestamp
        timestamp = datetime.datetime.now().strftime("%Y%m%d%H%M%S")

        # Dynamically generate a file name using the username, timestamp, and file extension
        filename1 = f"Output_Swift/{self.gain}_{self.rtia_og}_{f1}_data_{timestamp}.{file_extension}"  # So this would be current_data_20240122111334.csv,
        # for example.
        filename2 = f"Output_Swift/{self.gain}_{self.rtia_og}_{f2}_data_{timestamp}.{file_extension}"
        print("filename1:", filename1)
        print("filename2:", filename2)

    
    def transform_data(self, data):
        print("transform_data")
        transformed_results = []
        for value in data:
            # transformed_result = ((float((int(value) - 32768))/AdcPgaGain) * ADCRefVolt/32768 * kFactor)/RtiaValue_Magnitude * 1e6  # The earlier variables were to correct the errors in the data.
            # transformed_result = (value / 2) + 2
            transformed_result = ((((value - 32768) / 32768) * (
                    self.vref / self.gainog) + self.vbias) / self.rtia_og) * 1e6  # uA
            #transformed_result = value
            transformed_results.append(transformed_result)  # Record all the transformed results in a table
            self.cur_temp.append(transformed_result)
        return transformed_results

    
    async def notification_handler1(self, sender, data):
        print("notification_handler1")
        await self.data_queue.put(data)


    async def write_to_file(self, filename, data):
        async with aiofiles.open(filename, 'a', newline='') as file:
            await file.write('\n'.join(map(str, data)))

    async def process_data(self):
        print("process_data")
        data = await self.data_queue.get()
        global total_received
        global volt_datapoints
        data_lenght = len(data)  # "How long is the data part of the message?"
        number_of_datapoints = math.floor(
            data_lenght / 2)  # We calculate the number of data points (not the same as the length of data). It's the length of the data, divided by two, then rounded down.

        # Add the number of points received in this message to the total number of points received.
        data_tuple = struct.unpack('<' + 'H' * number_of_datapoints, data)  # This is to decode the message. The first argument is the format, the second is what we are unpacking.

        copy = False
        if self.disco:
            self.temp_prev = data_tuple
            #print("Changing temp_prev")
        if not self.disco and volt_datapoints != 0:
            #print(data_tuple)
            if data_tuple == self.temp_prev:
                copy = True
                print(f"copy: {copy}")
        first_element = struct.unpack('B', data[0:1])[0]
        second_element = struct.unpack('BB', data[0:2])[1]
        #print(first_element, second_element)

        if first_element == 42 and second_element == 42 and not copy:  # If the first element in the message is 42, the second element (the first element is at index 0) corresponds to the number of points in the file.
            volt_datapoints = data_tuple[1]
            total_received = 0
            # print("something")
        else:  # In the other case, don't create a file.
            create_file = False

        if total_received == 0:
            self.generate_filenames()
            print("generate_filenames")
            self.cur_temp = []

        if not copy:
            total_received = total_received + number_of_datapoints

        if volt_datapoints == 0:
            self.miscount = self.miscount + 1
            #print(data_tuple)
            if self.miscount > 1:
                self.restart = 1

        self.disco = False
        #print(data_tuple)
        if not copy and volt_datapoints != 0:
            self.miscount = 0
            await self.write_to_file(filename2, data_tuple)
            transformed_data = self.transform_data(data_tuple)
            await self.write_to_file(filename1, transformed_data)
            await asyncio.sleep(1)

        print(f"total_received: {total_received}")
        print(f"volt_datapoints: {volt_datapoints}")

        if (
                volt_datapoints + 122 > total_received >= volt_datapoints or total_received >= self.num) and volt_datapoints > 0:  # If the number of points received is equal to or greater than the number of points expected...
            # create_file = True  # Create a file and reset the parameters.
            print("Finished receiving")
            total_received = 0  # Reset those values
            volt_datapoints = 0
            cur_t = asyncio.get_event_loop().time()  # Get current time
            temp_table = []
            print("Cur length: ", len(self.cur_temp))
            temp_table.append(cur_t)
            temp_table.append(self.V1)
            temp_table.append(self.V2)
            temp_table.append(self.V_step)
            temp_table.append(self.cur_temp)

            if not self.cont or self.stop:
                self.executing = False
            # threading.Thread(target=self.write3).start()
            # self.record_doc.data_tab[self.test_num].rec_time = asyncio.get_event_loop().time()
            self.results_queue.put(temp_table, True, None)
            self.test_num = self.test_num + 1
            # self.record_doc.add_data_cont(self.test_num)
            end_time = asyncio.get_event_loop().time()
            total = end_time - self.start_time
            print(f"time: {total}")
            self.error_count = 0
            self.start_time = asyncio.get_event_loop().time()
        else:
            if number_of_datapoints < 122 or total_received > volt_datapoints + 122:
                self.cur_temp = []
                volt_datapoints = 0
                #if not copy:
                # self.record_doc.data_tab[self.test_num].restart = (self.record_doc.data_tab[self.test_num].restart + 1)
                #    pass
                if not self.cont or self.stop:
                    self.executing = False

        self.disco = False

    def __init__(self):  # This is for when we create the object
        self.d = None  # We are creating some variables that are specific to the object and can be changed and accessed
        # by other functions and other code
        self.executing = False
        self.cur_temp = []
        self.results_queue = queue.Queue(100)
        self.data_queue = asyncio.Queue()
        self.V1 = 0
        self.V2 = None
        self.V_step = None
        self.gain = None
        self.freq = None
        self.amp = None
        self.V1_s = None
        self.V2_s = None
        self.first = False
        self.previous_ndp = 0
        self.num = 0
        self.disco = True
        self.gainog = 0
        self.cont = False
        self.start_time = 0
        self.temp_prev = []
        self.stop = False
        self.restart = 0
        # self.record_doc = Recorder("Test_mr_weekend")
        self.test_num = 0
        self.miscount = 0  # To check if we're receiving empty packets.
        self.error_count = 0
        self.wait = False
        self.rtia_og = 1
        self.vref = 1.835  # Change later
        self.vbias = 1.11  # Change later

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

    async def run_cmd(self, Vv1: int, Vv2: int, Vvp: int, I_max: int, new_freq: int, new_amp: int, is_forever):
        self.start_time = asyncio.get_event_loop().time()
        process_task = asyncio.create_task(self.process_data())
        # self.record_doc.initial_time = asyncio.get_event_loop().time()
        # self.record_doc.add_data_cont(self.test_num)
        self.stop = False
        self.V1 = abs(Vv1)  # All integers sent must be positive
        self.wait = True
        if Vv1 < 0:  # V1_s represents the sign of V1. 0 for positive (or 0), 1 for negative
            self.V1_s = 1
        else:
            self.V1_s = 0
        self.V2 = abs(Vv2)
        if Vv2 < 0:
            self.V2_s = 1
        else:
            self.V2_s = 0
        self.V_step = Vvp  # Save the values as global values
        #print(optimize(I_max))
        # self.rtia_og, rload, new_gain = optimize(I_max)
        self.rtia_og = I_max  # Remove once problem is fixed
        self.rtia = self.determine_rtia(self.rtia_og)
        #self.rtia = 0
        self.gainog = 1.5  # new_gain
        self.gain = self.determine_gain_code(
            1.5)  #new_gain)  # Olive has made a code to translate the possible gain values into integers. This function will translate the desired gain into the corresponding integer
        self.freq = new_freq
        self.amp = new_amp
        self.cont = is_forever
        self.executing = True
        self.num = 2 * abs(Vv2 - Vv1) / self.V_step
        # Seeing as V1, V2 and frequency can have a value above 255, they will require two bytes.
        # bytearray will not accept values that need 2 bytes. We will need to split these numbers into 2 bytes so we can fit them into the bytearray
        #param = [self.V1_s, V1_b0, V1_b1, self.V2_s,  V2_b0, V2_b1, self.V_step, self.gain, self.rtia, freq_b0, freq_b1, self.amp]  # Save every value into an int array
        #param = [self.V1_s, V1_b0, V1_b1, self.V2_s, V2_b0, V2_b1, self.V_step]
        param = [self.V1, self.V2, self.V_step, self.gain, self.rtia, self.freq, self.amp]
        print(param)
        parameters = bytearray()
        for value in param:
            parameters.extend((value & 0xFF, (value >> 8) & 0xFF))
        #parameters = bytearray(param)  # Transform int array into a byte array
        #print("Parameters test:")
        #print(parameters)

        self.first = True
        #while self.d == None or self.d == "None":
        #    self.d = await self.connect()
        while True:
            try:
                #while self.d == None or self.d == "None":
                #    self.d = await self.connect()
                #print("Wait")
                print("In True")
                async with BleakClient(self.d) as self.client:
                    print("hey")
                    await asyncio.sleep(1)
                    if self.client.is_connected and self.first:  # Self-explanatory
                        print(f"device address:{self.d}")
                        print("Connected, first time")
                        await self.client.start_notify(SENSOR_DATA_UUID, self.notification_handler1,
                                                    keyword='force_indicate')
                        print("Notification handler started")
                        if is_forever:
                            await self.client.write_gatt_char(CONTINUOUS_RUN_UUID, parameters, response=True)
                            #print("restart")
                        else:
                            await self.client.write_gatt_char(RUN_UUID, parameters, response=True)

                    if self.client.is_connected:  # Self-explanatory

                        print("Connected, subsequent time")
                        # print(f"device address:{self.d}")
                        if not self.first:
                            await self.client.start_notify(SENSOR_DATA_UUID, self.notification_handler1,
                                                        keyword='force_indicate')  # Wait for a message from the client
                            print("await self.client.start_notify done, not first")
                        # await client.start_notify(DUMMY_DATA_UUID, notification_handler2)
                        print("start_notify done!")
                        while self.client.is_connected:  # While client is connected, sleep
                            print("While client is connected, sleep")
                            await asyncio.sleep(1)
                            if not self.executing:
                                print("not self.executing")
                                break
                            if self.stop:
                                print("stop pressed")
                                await self.client.write_gatt_char(STOP_CMD_UUID, b"1", response=True)
                                await asyncio.sleep(20)

                    if not self.executing:
                        print("not self.executing")
                        break
                    self.first = False
                    print("Connection lost. Reconnecting...")  # If connection is lost
                    self.disco = True
                print("Out of async")
            except Exception as e:
                print("Error in run_cmd:", e)
                await asyncio.sleep(5)
        print("Out of while(True)")

        process_task.cancel()
        try:
            await process_task
        except asyncio.CancelledError:
            pass
        
        self.wait = False

    async def stop_cmd(self):

        print("Stop")
        async with BleakClient(self.d) as self.client:  # The client is the one we found through connect()
            # Connect to the GATT server
            if self.client.is_connected:
                await self.client.write_gatt_char(STOP_CMD_UUID, b"1", response=True)

        self.executing = False
        self.stop = True

    async def seek(self):  # Search for a connection
        # print("Connecting to the device...")
        while True:
            try:
                self.d = await self.connect()  # Try to connect
                # if not self.d:
                # print("Device not found")
                # else:
                # print("BlueNRGA Address received!")
            except Exception as e:
                print("Error occurred while connecting to GATT server:", e)
                await asyncio.sleep(5)

# if __name__ == "__main__":
#    asyncio.run(main())
