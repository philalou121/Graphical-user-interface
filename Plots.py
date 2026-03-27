import matplotlib
import matplotlib.pyplot as plt
from Utils import debug
from dateutil import tz
import tkinter as tk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
import numpy as np
import matplotlib.ticker as ticker
from scipy.signal import savgol_filter

class Plot():
    prev_min_pt = None
    prev_max_pt = None
    prev_ref_point_tit = None
    prev_ref_point_swv = None

    def __init__(self,master,frame):
        """Initializes plots
                param self: reference to parent object
                """
        self.master = master
        self.min_pt = 10000
        self.max_pt = -10000
        self.ref_pt_tit = 0
        self.ref_pt_swv = 0


        plt.rcParams['axes.grid'] = True  # enables all grid lines globally

        self.fig = plt.figure(dpi=100)
        ######################################################## voltammogram graph ###############################################################
        self.volt_graph = self.fig.add_subplot(2, 2, 1)
        self.volt_graph.set_title("Voltammogram")
        self.volt_graph_data = {"raw_data": self.volt_graph.plot([], [], '-', color='g')[0],
                                "smooth_data": self.volt_graph.plot([], [], '-', color='r')[0],
                                "baseline": self.volt_graph.plot([], [], '-', color='c')[0],
                                "testf": self.volt_graph.plot([], [], '-', color='b')[0],
                                "test_base": self.volt_graph.plot([], [], '-', color='rebeccapurple')[0]}
        
        # self.gain = self.volt_graph.twinx()
        # self.gain = self.volt_graph()
        #self.gain.set_ylabel("Normalized gain (%)", color='b')
        # self.gain_data = {
        #               "Gain": self.gain.plot([], [], '-', color='b')[0],
        #               "PeakX": self.gain.plot([], [], '-', color='r')[0],
        #               "PeakY": self.gain.plot([], [], '-', color='r')[0],
        #               }
        self.volt_graph.set_xlabel("Stimulus (mV)")
        self.volt_graph.set_ylabel("Current (µA)", color='g')  # Filtered current is on the same plot
        self.volt_graph.get_xaxis().set_major_locator(matplotlib.ticker.AutoLocator())
        self.volt_graph.get_xaxis().set_minor_locator(matplotlib.ticker.AutoMinorLocator())
        self.volt_graph.get_yaxis().set_major_locator(matplotlib.ticker.AutoLocator())
        self.volt_graph.get_yaxis().set_minor_locator(matplotlib.ticker.AutoMinorLocator())
        ######################################################## real time peaks graph ###############################################################
        self.rt_peak = self.fig.add_subplot(2, 2, 2)
        self.rt_peak.set_title("Voltage peaks")
        self.rt_peak_data = {   "rt Peaks": self.rt_peak.plot([], [], '-', color="b")[0],
                                "rt Peaks max": self.rt_peak.plot([], [], '-', color="c")[0],
                                "rt Peaks min": self.rt_peak.plot([], [], '-', color="c")[0],
                                "current rt Peak": self.rt_peak.plot([], [], '-', color="r")[0]
                                }
        self.rt_peak.set_xlabel("Time (h)")
        self.rt_peak.set_ylabel("Peak Voltage(mV)")  # Battery/signal strength can be also on this plot
        # self.rt_peak.get_xaxis().set_major_formatter(matplotlib.dates.DateFormatter('%Y-%m-%d %H:%M:%S', tz=tz.gettz('America/Montreal')))
        # self.rt_peak.get_xaxis().set_major_locator(matplotlib.dates.AutoDateLocator())
        self.rt_peak.get_xaxis().set_major_locator(matplotlib.ticker.AutoLocator())
        self.rt_peak.get_xaxis().set_minor_locator(matplotlib.ticker.AutoMinorLocator())
        self.rt_peak.get_yaxis().set_major_locator(matplotlib.ticker.AutoLocator())
        self.rt_peak.get_yaxis().set_minor_locator(matplotlib.ticker.AutoMinorLocator())
        # plt.setp(self.rt_peak.get_xticklabels(), rotation=45, horizontalalignment='right')
        plt.setp(self.rt_peak.get_xticklabels(), rotation=0, horizontalalignment='center')
        ####################################################### titration graph ###############################################################
        self.titration = self.fig.add_subplot(2, 2, 4)
        self.titration.set_title("Titration")
        self.titration.get_yaxis().set_major_locator(matplotlib.ticker.AutoLocator())
        self.titration.get_yaxis().set_minor_locator(matplotlib.ticker.AutoMinorLocator())
        self.titration.get_xaxis().set_major_locator(matplotlib.ticker.AutoLocator())
        self.titration.get_xaxis().set_minor_locator(matplotlib.ticker.AutoMinorLocator())
        self.titration_data ={
                                "titration": self.titration.semilogx([], [], '-', color='b', label="titration curve", marker='o')[0],
                                "fit": self.titration.semilogx([], [], '-', color='r', label="Hill fit")[0],
                                "lims": self.titration.semilogx([], [], 'ro', color='r', label="Hill limits")[0],
                                "ref": self.titration.semilogx([], [], 'ro', color='lime', label="Reference point")[0]
                                }
        self.titration.set_xlabel("Concentration (mol/L)")
        self.titration.set_ylabel("Gain (%)")

        ####################################################### real time concentration graph ###############################################################
        self.rt_concentration = self.fig.add_subplot(2, 2, 3)
        self.rt_concentration.set_title("Measured concentration")
        # self.rt_concentration_data = {"rt concentration": self.rt_concentration.semilogy([], [], marker='.', ls='-',
        #                                                                                  label="Concentration")[0],
        #                               "ref": self.rt_concentration.semilogy([], [], marker='*', color='lime',
        #                                                                     label="Reference point")[0]}
        self.rt_concentration_data = {"rt concentration": self.rt_concentration.plot([], [] , marker='.', ls='-',
                                                                                        label="Concentration")[0],
                                     "ref": self.rt_concentration.plot([], [], marker='*', color='lime',
                                                                           label="Reference point")[0]}

        # self.rt_concentration.get_xaxis().set_major_formatter(matplotlib.dates.DateFormatter('%Y-%m-%d %H:%M:%S', tz=tz.gettz('America/Montreal')))
        # self.rt_concentration.get_xaxis().set_major_locator(matplotlib.dates.AutoDateLocator())
        # self.rt_concentration.get_xaxis().set_major_formatter(matplotlib.dates.DateFormatter('%H:%M:%S', tz=tz.gettz('America/Montreal')))
        # self.rt_concentration.get_xaxis().set_major_locator(matplotlib.dates.AutoDateLocator())
        # self.rt_concentration.get_xaxis().set_major_formatter(ticker.FuncFormatter(lambda x, _: f"{x:.2f}"))
        # self.rt_concentration.get_xaxis().set_major_locator(ticker.MaxNLocator(integer=True))
        # self.rt_concentration.get_xaxis().set_major_locator(matplotlib.ticker.AutoLocator())
        # self.rt_concentration.get_xaxis().set_minor_locator(matplotlib.ticker.AutoMinorLocator())
        # plt.setp(self.rt_concentration.get_xticklabels(), rotation=45, horizontalalignment='right')
        # plt.setp(self.rt_concentration.get_xticklabels(), rotation=0, horizontalalignment='center')
        self.rt_concentration.set_xlabel("Time (h)")
        self.rt_concentration.set_ylabel("Concentration (µmol/L)")

        # self.annot = self.rt_concentration.annotate("", xy=(0, 0), xytext=(15, 15), textcoords="offset points",
        #                                             bbox=dict(boxstyle="round", fc="w"),
        #                                             arrowprops=dict(arrowstyle="->"))
        # self.annot.set_visible(False)

        # Connect hover event
        # self.fig.canvas.mpl_connect("motion_notify_event", self.on_hover)

    # def update_annotation(self, line, ind):
    #     x_data = line.get_xdata()
    #     y_data = line.get_ydata()
    #     idx = ind["ind"][0]
    #     pos = (x_data[idx], y_data[idx])
    #     self.annot.xy = pos
    #     self.annot.set_text(f"Index: {idx}\n({pos[0]}, {pos[1]})")
    #     self.annot.set_visible(True)
    #
    # def on_hover(self, event):
    #         vis = self.annot.get_visible()
    #         if event.inaxes == self.rt_concentration:
    #             for line in self.rt_concentration_data.values():
    #                 contains, ind = line.contains(event)
    #                 if contains:
    #                     self.update_annotation(line, ind)
    #                     self.fig.canvas.draw_idle()
    #                     return
    #             if vis:
    #                 self.annot.set_visible(False)
    #                 self.fig.canvas.draw_idle()

   ##############################################################################################################################################################

        frame_plots = tk.Frame(master=frame)
        frame_controls = tk.Frame(master=frame)
        frame_slider = tk.Frame(master=frame_controls)
        frame_toolbar = tk.Frame(master=frame_controls)

        self.change_ref = tk.BooleanVar(frame_toolbar, False)
        change_val = {"Change Hill Limits": False,
                      "Change Reference Point": True}


        self.canvas = FigureCanvasTkAgg(self.fig, master=frame_plots)  # A tk.DrawingArea.
        self.canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        self.toolbar = NavigationToolbar2Tk(canvas=self.canvas, window=frame_toolbar, pack_toolbar=False)

        # remove some buttons at the bottom of the plot part of the window
        self.toolbar.toolitems = (('Pan', 'Left button pans, Right button zooms\nx/y fixes axis, CTRL fixes aspect', 'move', 'pan'),
                                  ('Zoom', 'Zoom to rectangle\nx/y fixes axis', 'zoom_to_rect', 'zoom'),
                                  ('Save', 'Save the figure', 'filesave', 'save_figure'))

        # Reinitialize the toolbar to apply button changes. This is a bit of a hack. Change if there is a better way.
        self.toolbar.__init__(canvas=self.canvas,
                              window=frame_toolbar,
                              pack_toolbar=False
                              )
        self.toolbar.pack(side=tk.LEFT, fill=tk.BOTH, expand=False, padx=5)
        for (text, value) in change_val.items():
            tk.Radiobutton(frame_toolbar, text=text, variable=self.change_ref, value=value).pack(side=tk.RIGHT)

        saverefswv = tk.Button(frame_toolbar, text="Save SWV Reference Point", command=lambda:saveref(),
                               state='disabled')
        saverefswv.pack(side=tk.RIGHT)
        def saveref():
            try:
                master.current_electrode.get_tests(master.Experiment_cBox.get())[
                    master.test_cBox.get()].save_ref_point(self.ref_pt_swv)
                master.current_electrode.save(master.data_path)
                saverefswv['state'] = 'disabled'
                saverefswv['bg'] = 'SystemButtonFace'
            except:
                print("Fail")

        # Annotation for hover effect
        self.annot = self.rt_concentration.annotate(
            "", xy=(0, 0), xytext=(15, 15),
            textcoords="offset points",
            bbox=dict(boxstyle="round", fc="w"),
            arrowprops=dict(arrowstyle="->")
        )
        self.annot.set_visible(False)

        # Connect the hover event
        self.fig.canvas.mpl_connect("motion_notify_event", self.on_hover)



        ###Original code
        # def onclick(event):
        #     try:
        #         if event.inaxes is not None:
        #             if event.inaxes is self.titration:
        #                 if master.titration_df is not None:
        #                     x = event.xdata
        #                     concentrations = (self.titration_data["titration"].get_data())[0]
        #                     minimum = {_conc: abs(_conc - x) for _conc in concentrations}
        #                     values = list(minimum.values())
        #                     min_val = np.min(list(minimum.values()))
        #                     conc_ = list(minimum.keys())[values.index(min_val)]
        #                     if self.change_ref.get():
        #                         self.ref_pt_tit = conc_
        #                         Plot.prev_ref_point = self.ref_pt_tit
        #                     else:
        #                         mid_val = np.median(concentrations)
        #                         if x <= mid_val:
        #                             self.min_pt = conc_
        #                         else:
        #                             self.max_pt = conc_
        #
        #                         print("Updating range")
        #                         Plot.prev_min_pt = self.min_pt
        #                         Plot.prev_max_pt = self.max_pt
        #
        #                 master.update_titration_graph = True
        #                 master.to_update_plots = True
        #                 master.save_titration_btn['bg'] = 'red'
        #             elif event.inaxes is self.rt_concentration:
        #                 print('hlo')
        #                 if master.titration_df is not None and master.raw_data_df is not None and master.test_cBox.get() == 'SWV':
        #                     print('allgud')
        #                     x = event.xdata
        #                     concentrations = (self.rt_concentration_data["rt concentration"].get_data())[0]
        #                     minimum = {_t: abs(_t - x) for _t in concentrations}
        #                     values = list(minimum.values())
        #                     min_val = np.min(list(minimum.values()))
        #                     self.ref_pt_swv = values.index(min_val)
        #                     Plot.prev_ref_point = self.ref_pt_swv
        #                     if saverefswv['state'] == 'disabled':
        #                         saverefswv['state'] = 'normal'
        #                         saverefswv['bg'] = 'red'
        #
        #                 master.update_titration_graph = True
        #                 master.to_update_plots = True
        #     except Exception as e:
        #         debug()
        #
        # self.canvas.mpl_connect('button_press_event', onclick)

###Trying to update
        def onclick(event):
            try:
                if event.inaxes is not None:
                    if event.inaxes is self.titration:
                        if master.titration_df is not None:
                            x = event.xdata
                            concentrations = (self.titration_data["titration"].get_data())[0]
                            minimum = {_conc: abs(_conc - x) for _conc in concentrations}
                            values = list(minimum.values())
                            min_val = np.min(list(minimum.values()))
                            conc_ = list(minimum.keys())[values.index(min_val)]

                            if event.button == 3:
                                if self.change_ref.get():
                                    self.ref_pt_tit = conc_
                                    Plot.prev_ref_point = self.ref_pt_tit
                                else:
                                    mid_val = np.median(concentrations)
                                    if x <= mid_val:
                                        self.min_pt = conc_
                                    else:
                                        self.max_pt = conc_

                                    print("Updating range")
                                    Plot.prev_min_pt = self.min_pt
                                    Plot.prev_max_pt = self.max_pt

                            elif event.button == 1:
                                print("left-click detected!")
                                return
                        master.update_titration_graph = True
                        master.to_update_plots = True
                        master.save_titration_btn['bg'] = 'red'
                    elif event.inaxes is self.rt_concentration:
                        print('hlo')
                        if master.titration_df is not None and master.raw_data_df is not None and master.test_cBox.get() == 'SWV':
                            print('allgud')
                            x = event.xdata
                            concentrations = (self.rt_concentration_data["rt concentration"].get_data())[0]
                            minimum = {_t: abs(_t - x) for _t in concentrations}
                            values = list(minimum.values())
                            min_val = np.min(list(minimum.values()))
                            if event.button == 3:
                                self.ref_pt_swv = values.index(min_val)
                                Plot.prev_ref_point = self.ref_pt_swv
                                if saverefswv['state'] == 'disabled':
                                    saverefswv['state'] = 'normal'
                                    saverefswv['bg'] = 'red'
                            elif event.button == 1:
                                print("left-click detected!")
                                return
                        master.update_titration_graph = True
                        master.to_update_plots = True
            except Exception as e:(
                debug())

        self.canvas.mpl_connect('button_press_event', onclick)

        def apply_tight_layout(event: tk.Event):
            """when resize the whole window, the plot part of the window is resized """
            try:
                if str(event.widget) == ".!frame.!frame.!canvas":
                    self.fig.tight_layout()
            except Exception as e:
                master.print(e)
                pass

        master.bind("<Configure>", apply_tight_layout)  # resize plots when window size changes, "Configure" comes from tk

        frame_plots.pack(side=tk.TOP, fill=tk.BOTH, expand=True, anchor='center')
        frame_controls.pack(side=tk.TOP, fill=tk.BOTH, expand=False, anchor='center')
        frame_controls.grid_columnconfigure(0, weight=1, uniform="group1")
        frame_controls.grid_columnconfigure(1, weight=1, uniform="group1")
        frame_controls.grid_rowconfigure(0, weight=1)
        frame_toolbar.grid(row=0, column=0, sticky="nsew", rowspan=2, columnspan=2)
        frame_slider.grid(row=0, column=1, sticky="ns")

    def update_annotation(self, ind):
        # Get the index of the hovered point
        idx = ind["ind"][0]
        pos = self.rt_concentration.get_offsets()[idx]
        self.annot.xy = pos
        text = f"Index: {idx}"
        self.annot.set_text(text)
        self.annot.set_visible(True)

    def on_hover(self, event):
        vis = self.annot.get_visible()
        if event.inaxes == self.rt_concentration:
            line = self.rt_concentration_data["rt concentration"]

            # contains is a tuple (bool, dict) in matplotlib
            contains, ind = line.contains(event)

            # Ensure contains is strictly a single boolean, and check the "ind" key
            if bool(contains) and "ind" in ind and len(ind["ind"]) > 0:
                x_data = line.get_xdata()
                y_data = line.get_ydata()
                idx = ind["ind"][0]
                pos = (x_data[idx], y_data[idx])
                self.annot.xy = pos
                self.annot.set_text(f"Index: {idx}\n({pos[0]:.2f}, {pos[1]:.2f})")
                self.annot.set_visible(True)
                self.canvas.draw_idle()
            else:
                if vis:
                    self.annot.set_visible(False)
                    self.canvas.draw_idle()


    def reset_titration_graph(self):
        self.titration_data["titration"].set_data([], [])
        self.titration_data["fit"].set_data([], [])
        self.titration_data["lims"].set_data([], [])
        self.titration.legend().set_visible(False)

    def reset_rt_graphs(self):
        self.volt_graph_data["raw_data"].set_data([], [])
        self.volt_graph_data["smooth_data"].set_data([], [])
        self.volt_graph_data["baseline"].set_data([], [])
        self.rt_peak_data["rt Peaks"].set_data([], [])
        self.rt_peak_data["rt Peaks max"].set_data([], [])
        self.rt_peak_data["rt Peaks min"].set_data([], [])
        self.rt_peak_data["current rt Peak"].set_data([], [])
        self.rt_concentration_data["rt concentration"].set_data([], [])

