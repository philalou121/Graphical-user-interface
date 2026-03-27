from tkinter import *

class Corr_Entry(Entry):
    def __init__(self, parent, init_val, width_val, font_val, justify_val, index, col_val, pady_val):
        vcmd = parent.register(self.validate)
        Entry.__init__(self, parent=parent, textvariable=init_val, width=width_val, font=font_val, justify=justify_val, validate='all', validatecommand=(vcmd, '%P'))
        self.grid(row=index, column=col_val, pady=pady_val)


        #self.text = Label(self, text='Name')
        #self.text.pack()
        #
        #self.name = Entry(self, validate='key', validatecommand=(vcmd, '%P'))
        #self.name.pack()
        #self.name.focus_set()
        #self.submit = Button(self, text='Submit', width=10,
        #                     state=DISABLED, command=self.callback)
        #self.submit.pack()
        #self.entered = Label(self, text='You entered: ')
        #self.entered.pack()

    #def callback(self):
    #    self.entered.config(text='You entered: ' + self.name.get())
    #    self.name.delete(0, END)
    def validate(self, P):
        check = str(P)
        print(check)
        check = check.removeprefix("-")
        print(check)
        if str.isnumeric(check) or check == "":
            return True
        else:
            return False


#root = Tk()
#frame = Corr_Entry(root)
#frame.pack()
#root.mainloop()