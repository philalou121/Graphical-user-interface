import json
import pandas as pd
import pickle

class titration():
    def __init__(self, electrode_name, name, folder: str, titration_df):
        self.electrode_name = electrode_name
        self.name = name
        self.path = folder
        self.titration_df = titration_df
        # self.type = "Hill"
        self.start_fit = 0
        self.end_fit = 1
        self.gain_point = 0

        self.results = pd.DataFrame(
            columns=[
                "time",
                "raw_voltages",
                "raw_currents",
                "baseline",
                "normalized_gain",
                "peak_voltage",
                "peak_current",
                "half_heigths",
                "smooth_data",
                "concentration",
                "frequency"
            ])

    def get_df(self):
        return self.titration_df

    def get_start_fit(self):
        try:
            return self.start_fit
        except:
            self.start_fit = None
            self.end_fit = None
            return self.start_fit

    def get_end_fit(self):
        try:
            return self.end_fit
        except:
            self.start_fit = None
            self.end_fit = None
            return self.end_fit

    def get_gain_point(self):
        try:
            return self.gain_point
        except:
            self.gain_point = 0
            return self.gain_point

    def save_titration(self, data):
        data.to_dict(orient='records')
        file_path = f"{self.path}//{self.electrode_name}({self.name}).csv"
        # Save DataFrame to a CSV file
        data.to_csv(file_path, index=False)  # Set index=False to not write row numbers

    def save(self, index_start, index_end, gain_pt, filepath:str):
        self.start_fit = index_start
        self.end_fit = index_end
        self.gain_point = gain_pt
        filepath = f"{filepath}\\{self.name}"
        with open(filepath, 'wb') as outp:  # Overwrites any existing file.
            pickle.dump(self, outp, pickle.HIGHEST_PROTOCOL)



    if __name__ == "__main__":
        pass