# import math

# This is my test for the parameters optimisation/customization -Fred

Rtia_ent = 0        # Rtia entered by user
Rtia_final = 0      # Rtia determined by table 24 of the document and used in the calculation of Volt_out
Rload = 0           # One of the resistors in the circuit
PGA = 1             # The gain (not Parental Guidance Advised)
Volt_out = 0        # The output voltage
I_max = 0           # Maximum current in the electrodes
Best_res = False    # Will this give us the best possible resolution?

# Equations in this situation:
# Volt_out = I_max*Rtia_final*PGA
# PGA = 1, 1.5, 2, 4 or 9
# Rtia_ent = 200, 1k, 2k, 3k, 4k, 6k, 8k, 10k, 12k, 16k, 20k, 24k, 30k, 32k, 40k, 48k, 64k, 85k, 96k, 100k, 120k, 128k,
# 160k, 196k, 256k or 512k
# Rload = 0, 10, 30, 50, 100, 1.6k (Rtia_ent >= 2k), 3.1k (Rtia_ent >= 4k) or 3.6k (Rtia_ent >= 4k)
# For Rtia_final, see https://www.analog.com/media/en/technical-documentation/data-sheets/ad5940-5941.pdf
# pages 41 and 42

# Note to self: Use scrolling list for PGA and Rtia_ent and Rload.
# Disable some values of Rload if Rtia_ent is too low and disable some values of Rtia_ent if Rload is too high.

def optimize(I_max):
    I_max = I_max*10**(-9)  # To make things easier for the chemists, the I_max input is in nA. But for the
    # calculations, we must put it back to A.
    Rtia_list = [200, 1000, 2000, 3000, 4000, 6000, 8000, 10000, 12000, 16000, 20000, 24000, 30000, 32000, 40000, 48000,
                 64000, 85000, 96000, 100000, 120000, 128000, 160000, 196000, 256000, 512000]
    PGA_list = [1, 1.5, 2, 4, 9]
    Vlist = [0.9, 0.9, 0.6, 0.3, 0.133]  # If PGA == 1 or PGA == 1.5, maximum safe voltage is 0.9. If PGA == 2, maximum
    # safe voltage is 0.6. If PGA == 4, maximum safe voltage is 0.3. If PGA == 9, maximum safe voltage is 0.133.
    gap_min = 1  # We need to keep the value of the lowest calculated gap (between the absolute maximum voltage (the one
    # in the documentation, the one we must not exceed), and the calculated maximum voltage with the current Rtia, Gap
    # and Rload) memorized. We will start it at 1, seeing as 0.9 is pretty much the maximum gap value we can have.
    for PGA_temp in PGA_list:  # We want to check every possible value of PGA to find the best possible
        # combination. (Yes, I have figured out for loops.) We put it in the temporary variable as we may not need to
        # save it
        V = Vlist[PGA_list.index(PGA_temp)]  # This is to select maximum safe voltage according to the PGA. This is less
        # safe than using a list of if's going one after the other, but as long as NO ONE TOUCHES EITHER LIST, it should
        # be fine. And this is faster and more compact.
        # print("PGA: ", PGA_temp)  # This was just for debugging
        # print("V: ", V)  # This was just for debugging.
        for Rtia_temp in Rtia_list:  # We want to check every possible value of Rtia to find the best possible
            # combination. (Yes, I have figured out for loops.)
            Rload_list = [0, -1000000000000]  # Olive has not implemented the Rload, so calculating it could lead to a
            # bad optimization. However, if the gap is already too big at Rload = 0, I want to know, so I don't keep
            # wasting my time calculating values that will assuredly be bigger than this one. But if Rload is ever
            # implemented into the SwiftMote's code, remove this line and uncomment the next ones.
            # if Rtia_temp >= 4000:  # Rload can only be equal to or higher than 1600 if Rtia is equal to or higher than
            # 2000. Rload can only be equal to or higher than 3100 if Rtia is equal to or higher than 4000
            #    Rload_list = [0, 10, 30, 50, 100, 1600, 3100, 3600]
            # elif Rtia_temp >= 2000:
            #    Rload_list = [0, 10, 30, 50, 100, 1600]
            # else:
            #    Rload_list = [0, 10, 30, 50, 100]

            for Rload_temp in Rload_list:  # See explanation in lines 39 to 41.
                gap = V - getV_out(Rtia_temp, Rload_temp, PGA_temp, I_max)  # Calculate the gap with the given
                # combination

                if gap < 0:  # That would mean the resulting max V value would be higher than safe. In that case, no
                    # need to keep calculating
                    break  # This takes us out of the loop
                elif gap < gap_min:  # If the gap is smaller than the previous smallest calculated gap,
                    gap_min = gap  # This gap is the new smallest gap
                    # print("gap min: ", gap_min)
                    Rtia_entf = Rtia_temp  # Assign the current values of Rtia, Rload and PGA to the final values.
                    # print("Rtia: ", Rtia_entf)
                    Rloadf = Rload_temp  # They may be dethroned, but for now, they are the final values.
                    # print("Rload: ", Rloadf)
                    PGAf = PGA_temp  # We still have to memorize them in case they are not dethroned.
                    # print("PGA: ", PGAf)
                else:  # If the value of the gap is above 0 and bigger than the current minimal gap value, we don't need
                    # to pay attention to it
                    pass  # Pass is a statement used in case we need an "else" or an "except" statement that is not
                    # empty, but we don't want anything to happen.
            if Rload_temp == 0:  # If the loop was broken while Rload_temp was equal to 0, that means the Rtia value
                # itself was big enough to make the gap negative (which means the theoretical maximum value of V would
                # be too big). In that case, no need to calculate for higher values of Rtia, as they will necessarily
                # give us gaps that are negative.
                break  # So we break the Rtia for loop.
            else:  # Otherwise, other combinations may work.
                pass
        if Rtia_temp == 200:  # If the loop was broken, that means Rload_temp was equal to 0, which means the Rtia value
            # itself was big enough to make the gap negative (which means the theoretical maximum value of V would be
            # too big). If that happened while Rtia_temp was equal to 200, that  means the PGA value itself was big
            # enough to make the gap negative. In that case, no need to calculate for higher values of PGA, as they will
            # necessarily give us gaps that are negative. # So we will stop the calculations right there.
            break
        else:
            pass

    return Rtia_entf, Rloadf, PGAf  # This is so that when we call the function, we will get these 3 very important
    # values back. Now, you see why we were stocking them as soon as we got a new smaller gap.

# if Volt_out > 0.9, disable save button


def getV_out(Rtia_ent, Rload, PGA, I_max):  # Function to calculate the maximum voltage output with the current Rtia,
    # Rload, PGA and Imax. Reference for calculations found at beginning of this file.
    if Rtia_ent == 200:  # If Rtia is equal to 200, Rtia_final (used in calculation of maximum voltage output, V_out)
        # will be calculated differently than in all other cases.
        Rtia_final = 100 - Rload + 110
    elif Rtia_ent == 0:  # If Rtia is equal to 0, Rtia_final will also be equal to 0.
        Rtia_final = 0
    else:  # This is how Rtia_final is calculated in 92.6% of cases
        Rtia_final = 100 - Rload + Rtia_ent

    V_out = I_max*Rtia_final*PGA

    return V_out  # Return the calculated value of maximum output voltage.


# if __name__ == "__main__":
#    blep, num, yu = optimize(1500)
#    print("Rtia: ", blep)
#    print("Rload: ", num)
#    print("PGA: ", yu)
