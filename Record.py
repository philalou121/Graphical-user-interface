import csv
import datetime
import asyncio
import threading
import time

class Recorder:
    def __init__(self, file_title):     # This is the function that is executed when you create a Recorder object. The
        # file_title is so that the title of the file is indicated when creating an object
        self.title = file_title         # We assign file_title as the value of the title attribute, which will determine
        # the name of .csv the file in which everything is recorded
        self.initial_time = 0           # This is the time at which we start our experiment.
        file_extension = "csv"          # The extension ("csv" like ".csv"
        self.data_tab = []              # The table in which we will store the recorded times
        if self.title == "" or self.title == None:  # If there is no assigned title...
            self.title = datetime.datetime.now().strftime("%Y%m%d%H%M%S")  # Name the file after the date and time of
            # its creation

        self.file = f"{self.title}.{file_extension}"  # We create the file with the title assigned and the .csv
        # extension
        self.write_file([self.initial_time, datetime.datetime.now().strftime("%Y%m%d%H%M%S")])  # On the top of the
        # file, the initial time and the date and time will be written.
        self.write_file(["#", "Interrupt", "Trec", "Tqueue", "Ttest", "Ttot", "Restart"])  # These will be on the second
        # row as the column titles.

    def write_file(self, content):  # Function to write in the file
        with open(self.file, 'a', newline='') as file:  # Open raw data file, append mode
            writer = csv.writer(file)   # We make a writer object
            writer.writerow(content)    # We use the writer object to write the content in a row
            file.close()                # We close the file right after to prevent data loss or corruption

    def record_data(self, num):                         # A function to record the data. Num represents the row number
        # in the table of which the content is to be recorded
        int_num = self.data_tab[num].int_num            # The number of disconnections
        rt = self.data_tab[num].rec_time                # Time at which the last packet was received
        qt = self.data_tab[num].queue_time              # Time at which the analysis of that test ended
        tot = qt - self.initial_time                    # Total time (Queue time - initial time)
        res = self.data_tab[num].restart                # Number of time the test started over (see line 58)
        try:
            tet = qt - self.data_tab[num-1].rec_time    # Time taken from start of test to end of analysis (so, from
            # time we received the last packet of the previous test to the queue time)
        except:
            tet = tot # If you can't do it, just put in the total time.
        self.write_file([num, int_num, rt, qt, tet, tot, res])  # Write in the data in the file
        print("Saved ", num)  # To see how many rows were saved.

    def add_data_cont(self, num):               # Add a data container
        self.data_tab.append(DataCont(num))     # Add a row to the data table, with the number assigned


class DataCont:
    def __init__(self, num):
        self.num = num          # Number of test
        self.rec_time = 0       # Time at which last data packet has been received
        self.int_num = 0        # Number of disconnections
        self.queue_time = 0     # Time at which the queue finished analysing a packet
        self.tot_time = 0       # Time between end of analysis of this test and start of whole experiment
        self.test_time = 0      # Total time between start of this test and end of data analysis
        self.restart = 0        # Number of restarts (if we get to the final packet and the number is not good, we throw
        # away all the packets and start over)


