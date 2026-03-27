import numpy as np
from scipy.signal import savgol_filter
from numpy import diff
from Utils import debug
import tkinter as tk
import pandas as pd
from typing import Union
from tkinter import messagebox
from scipy.optimize import curve_fit
from sklearn.metrics import r2_score
from sklearn import metrics
from scipy.interpolate import CubicSpline
import peakutils
from statsmodels.nonparametric.smoothers_lowess import lowess


def load_experiment(master, filepath: str, df_type: str, exp_name: str):
    master.print(f"Loading {exp_name}")
    try:
        try:
            df_i = pd.read_json(filepath, orient="index", compression='infer')

            if df_type == 'titration':
                master.Titration_df.add_dataframe(exp_name)
            elif df_type == 'experiment':
                master.Experiment_df.add_dataframe(exp_name)

            for row in df_i.index:
                voltages = list(df_i.loc[row]["raw_voltages"])
                currents = list(df_i.loc[row]["raw_currents"])
                concentration = df_i.loc[row]["concentration"]
                frequency = df_i.loc[row]["frequency"]
                time = df_i.loc[row]["time"]
                readable_time = df_i.loc[row]["readable_time"]

                if df_type == 'titration':
                    master.Titration_df.add_data_to_df(exp_name,
                                                       time,
                                                       readable_time,
                                                       voltages,
                                                       currents,
                                                       concentration,
                                                       frequency)

                elif df_type == 'experiment':
                    master.Experiment_df.add_data_to_df(exp_name,
                                                        time,
                                                        readable_time,
                                                        voltages,
                                                        currents,
                                                        concentration,
                                                        frequency)

                else:
                    raise Exception("datafram type doesn't exists")
        except Exception as e:
            debug()
            tk.messagebox.showerror('Warning', "File not found")
            return 0

    except Exception as e:
        debug()
        tk.messagebox.showerror('Warning', "File not found")
        return 0


def extract_gains(voltages: list[float], currents: list[float]) -> dict:
    # border = 20
    # zeros_trim = np.zeros(border)
    volt = voltages[:]  # I need the full voltage list for my polyfit -Fred
    cur = currents[:]  # Same with the current -Fred
    
    smoothed = lowess(cur, range(len(cur)), frac=0.1)
    print(smoothed)
    data_smooth = smoothed[:, 1]
    print("I'm in 3")
    print(data_smooth)

    #print("BUMP", bump_start, " ", bump_end)
    max_smooth = max(data_smooth[:])
    top_index = np.where(np.isclose(data_smooth[:], max_smooth, rtol=1e-6))[
        0]  # Find the index of the top value. I had to do an approximation because the code was behaving like an idiot.
    print("I'm in 4")
    top_index_true = top_index[0]  # np.where may return multiple values, so this is so we only take the first one.
    bump_start, bump_end, bump_start_val, bump_end_val = bump_lim(data_smooth, top_index_true)
    ######################## create baseline by adding values between start and end of bump ########################
    data_baseline = baseline(cur, data_smooth, bump_start, bump_end, bump_start_val, bump_end_val)
    bas = []
    bas.append(slope_and_in_val(bump_start, bump_end, bump_start_val, bump_end_val))
    print(bas)

    try:
        # normalized_gain = list([(data_smooth[i] - data_baseline[i])/data_baseline[i] for i in range(len(data_smooth))])
        normalized_gain = list([(data_smooth[i] - data_baseline[i]) for i in range(len(data_smooth))])
        #print("norm gain", normalized_gain)
        #print("data smooth: ", data_smooth)

        # Reordered the operations (substract the baseline and then find the max current index) -Thomas
        max_normalized_gain = max(normalized_gain[:])
        top_index_gain = np.where(np.isclose(normalized_gain[:], max_normalized_gain, rtol=1e-6))[
            0]  # Find the index of the top value. I had to do an approximation because the code was behaving like an idiot. -Fred
        top_index_gain_true = top_index_gain[
            0]  # np.where may return multiple values, so this is so we only take the first one.

        max_gain_index = top_index_gain_true  # data_smooth.index(np.max(data_smooth))
        #print("max gain", max_gain_index)
        ################################## half heigth width ##################################
        half_gain = np.max(normalized_gain) / 2
        abs_dict = {i: abs(gain - half_gain) for i, gain in enumerate(normalized_gain[:max_gain_index])}
        #print("abs dict: ", abs_dict)
        pt1 = min(abs_dict, key=abs_dict.get, default=0) # type: ignore

        abs_dict = {i + max_gain_index: abs(gain - half_gain) for i, gain in
                    enumerate(normalized_gain[max_gain_index:])}
        pt2 = min(abs_dict, key=abs_dict.get) # type: ignore

    except Exception:
        return debug() # type: ignore
    else:  # This runs if there was no error in the try block

        # Assuming max_gain_index is the index of the peak
        left_index = max_gain_index - 1
        right_index = max_gain_index + 1
        try:
            p_difference_left = ((normalized_gain[max_gain_index] - normalized_gain[left_index]) /
                                 normalized_gain[left_index]) * 100
        except:
            p_difference_left = ((normalized_gain[max_gain_index] - normalized_gain[max_gain_index]) /
                                 normalized_gain[max_gain_index]) * 100
        try:
            p_difference_right = ((normalized_gain[max_gain_index] - normalized_gain[right_index]) /
                                  normalized_gain[right_index]) * 100
        except:
            p_difference_right = ((normalized_gain[max_gain_index] - normalized_gain[max_gain_index]) /
                                  normalized_gain[max_gain_index]) * 100
            
        peak_current = normalized_gain[max_gain_index]
        print(f"peak current: {peak_current}")
        if p_difference_left < -1 or p_difference_right < -1:
            # If both are above 1, average with the larger difference
            if p_difference_left < -1 and p_difference_right < -1:
                if p_difference_left < p_difference_right:
                    peak_current = (normalized_gain[max_gain_index] + normalized_gain[left_index]) / 2
                else:
                    peak_current = (normalized_gain[max_gain_index] + normalized_gain[right_index]) / 2
            # If only one is above 1, average with that neighbor
            elif p_difference_left < -1:
                peak_current = (normalized_gain[max_gain_index] + normalized_gain[left_index]) / 2
            elif p_difference_right < -1:
                peak_current = (normalized_gain[max_gain_index] + normalized_gain[right_index]) / 2
        try:
            bas_coeff = np.poly1d(np.polyfit(volt, data_baseline, 1))
            gain_coeff = np.poly1d(np.polyfit(volt, normalized_gain, 6))
        except:
            volti = volt[2:]
            bas_coeff = np.poly1d(np.polyfit(volti, data_baseline, 1))
            gain_coeff = np.poly1d(np.polyfit(volti, normalized_gain, 6))
        return {"gain coefs": gain_coeff,
                "baseline coefs": bas_coeff,
                "peak current": normalized_gain[max_gain_index],
                "smooth_data": data_smooth,
                "peak voltage": volt[top_index_gain_true],
                "half-height voltages": [volt[pt1], volt[pt2]]}


def bump_lim(sec_smooth, peak_volt_x):
    goal = 0
    zero_right_x = 0
    zero_left_x = 0
    zero_right_y = 0
    zero_left_y = 0
    while zero_left_x == 0:
        prev_slope = 0
        index = peak_volt_x - 1
        slope_tab = []
        while index != 0:
            slope = sec_smooth[index - 1] - sec_smooth[index]
            slope_tab.append(slope)
            if abs(slope) <= goal:
                zero_left_x = index
                zero_left_y = sec_smooth[index]
                break
            elif slope > 0 > prev_slope:
                zero_left_x = index
                zero_left_y = sec_smooth[index]
                break
            elif slope < 0 < prev_slope:
                zero_left_x = index
                zero_left_y = sec_smooth[index]
                break
            else:
                index -= 1
                prev_slope = slope

        for val in slope_tab:
            val = abs(val)
        goal += 0.0005 * sec_smooth[peak_volt_x]
    goal = 0
    while zero_right_x == 0:
        prev_slope = 0
        index = peak_volt_x + 1
        while index != 0:
            try:
                trial = sec_smooth[index + 1]
            except:
                if index == peak_volt_x + 1:
                    try:
                        zero_right_x = index
                        zero_right_y = sec_smooth[index]
                    except:
                        zero_right_x = peak_volt_x
                        zero_right_y = sec_smooth[peak_volt_x]
                break
            else:
                slope = (sec_smooth[index] - sec_smooth[index + 1])
                if abs(slope) <= goal or (slope > 0 > prev_slope) or (slope < 0 < prev_slope):
                    zero_right_x = index
                    zero_right_y = sec_smooth[index]
                    break
                else:
                    index += 1
                    prev_slope = slope
        goal += 0.0005 * sec_smooth[peak_volt_x]
    return zero_left_x, zero_right_x, zero_left_y, zero_right_y


def slope_and_in_val(x_1, x_2, y_1, y_2):  # Basic sec.3 math
    slope = (y_2 - y_1) / (x_2 - x_1)  # Slope value
    in_val = y_1 - slope * x_1  # Initial value
    return slope, in_val


def baseline(data, smoothed, zero_left_x, zero_right_x, zero_left_y, zero_right_y):
    slope, in_val = slope_and_in_val(zero_left_x, zero_right_x, zero_left_y, zero_right_y)

    blist = []
    xlist = []
    for i in list(range(0, len(data))):
        xlist.append(i)
        if zero_left_x < i < zero_right_x:
            blist.append(slope * i + in_val)
        else:
            blist.append(smoothed[i])
    xx = np.asarray(xlist, 'float64')
    print(xx)
    yy = np.asarray(blist, 'float64')
    print(yy)
    base_new = peakutils.baseline(np.asarray(blist), deg=1, max_it=3, tol=1e-2)
    return base_new

class HillFit:
    def __init__(
            self,
            x_data: Union[list[float], np.ndarray],
            y_data: Union[list[float], np.ndarray],
            *,
            bottom_param: bool = True,
    ) -> None:
        self.x_data = np.array(x_data)
        self.y_data = np.array(y_data)
        self.bottom_param = bottom_param

    def _equation(self, x: np.ndarray, *params) -> np.ndarray:
        self.top = params[0]
        self.bottom = params[1] if self.bottom_param else 0
        self.ec50 = params[2]
        self.nH = params[3]

        return self.bottom + (self.top - self.bottom) * x ** self.nH / (
                self.ec50 ** self.nH + x ** self.nH)

    def _get_param(self, curve_fit_kws: dict) -> list[float]:
        try:
            min_data = np.amin(self.y_data)
            max_data = np.amax(self.y_data)

            h = abs(max_data - min_data)
            param_initial = [max_data, min_data, 0.5 * (self.x_data[-1] - self.x_data[0]), 1]
            param_bounds = (
                [max_data - 0.5 * h, min_data - 0.5 * h, self.x_data[0] * 0.1, 0.01],
                [max_data + 0.5 * h, min_data + 0.5 * h, self.x_data[-1] * 10, 100],
            )
            curve_fit_kws.setdefault("p0", param_initial)
            curve_fit_kws.setdefault("bounds", param_bounds)
            popt, _ = list(curve_fit(self._equation, self.x_data, self.y_data, **curve_fit_kws)) # error here
            return [float(param) for param in popt]
        except Exception:
            debug()

    def fitting(self, sigfigs: int = 6):
        try:
            curve_fit_kws = {}
            self.x_fit = np.logspace(
                np.log10(self.x_data[0]), np.log10(self.x_data[-1]), len(self.y_data)
            )
            params = self._get_param(curve_fit_kws)
            self.y_fit = self._equation(self.x_fit, *params)
            self.r_2 = r2_score(self.y_data, self.y_fit)
        except ValueError:
            self.r_2 = 1000
        else:
            self.equation = f"{round(self.bottom, sigfigs)} + ({round(self.top, sigfigs)}-{round(self.bottom, sigfigs)})*x**{(round(self.nH, sigfigs))} / ({round(self.ec50, sigfigs)}**{(round(self.nH, sigfigs))} + x**{(round(self.nH, sigfigs))})"
            self.params = params

#Thank you Hannah Montana for blessing this code -Fred
#It's a small superstition. My codes work better when I listen to Hannah Montana music, so, like in the newspapers where you have to thank the christian god or whichever saint you prayed to for favour obtained, I pay my dues by commenting this in my code.
