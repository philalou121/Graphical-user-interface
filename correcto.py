from tkinter import *

class MyFrame(Frame):
    def __init__(self, parent):
        Frame.__init__(self, parent)
        self.text = Label(self, text='Name')
        self.text.pack()
        vcmd = parent.register(self.validate)
        self.name = Entry(self, textvariable="Hi")#, validate='key', validatecommand=(vcmd, '%P'))
        self.name.pack()
        self.name.focus_set()
        self.othername = Entry(self, validate='key', validatecommand=(vcmd, '%P'))
        self.othername.pack()
        self.submit = Button(self, text='Submit', width=10,
                             state=DISABLED, command=self.callback)
        self.submit.pack()
        self.entered = Label(self, text='You entered: ')
        self.entered.pack()

    def callback(self):
        self.entered.config(text='You entered: ' + self.name.get())
        self.name.delete(0, END)

    #self.master.bind('-', lambda event: print("-"))
    def validate(self, P):
        check = str(P)
        print(check)
        check = check.removeprefix("-")
        print(check)
        if str.isnumeric(check) or check == "":
            return True
        else:
            return False


root = Tk()
frame = MyFrame(root)
frame.pack()
root.mainloop()