from CoolProp.CoolProp import PropsSI
import numpy as np
import matplotlib.pyplot as plt

from scipy.optimize import root


def water_enthalpy(temperature, pressure):
    return PropsSI("H", "T", temperature, "P", pressure * 1e6, "Water") / 1000


def water_temperature(enthalpy, pressure):
    return PropsSI("T", "H", enthalpy * 1000, "P", pressure * 1e6, "Water")


# TODO:
# initialize a heat exchanger object
# calculate heat flow according to logarithmic mean temperature difference
# calculate heatflow according to discretized equations for N=2,5,10, 20
# see if discretized equations converges on analytical value
# implement temporal part of discretized equations


class heatExchanger:
    def __init__(self, UA,Th_i,Th_o,Tc_i,Tc_o, mh, mc, n,P_primary,P_secondary):
        self.ua = UA/n
        self.Th_i = Th_i
        self.Th_o = Th_o
        self.Tc_i = Tc_i
        self.Tc_o = Tc_o
        self.mh = mh
        self.mc = mc
        self.n = n
        self.P_primary = P_primary
        self.P_secondary = P_secondary

        self.primary_hotleg = water_enthalpy(self.Th_i, P_primary)
        self.primary_coldleg = water_enthalpy(self.Th_o, P_primary)
        self.secondary_hotleg = water_enthalpy(self.Tc_o, P_secondary)
        self.secondary_coldleg = water_enthalpy(self.Tc_i, P_secondary)


    def meanlog(ThL,TcL,Th0,Tc0):
        """
        mean log temperature difference formula for two stream steady flow
        :param ThL: Temperature of hot/primary side at end of exchanger x = L
        :param TcL: Temperature of cold/secondary side at end of exchanger x = L
        :param ThL: Temperature of hot/primary side at start of exchanger x = 0
        :param TcL: Temperature of cold/secondary side at start of exchanger x = 0
        """
        Td1 = ThL - TcL
        Td2 = Th0 - Tc0
        Tlm = (Td1 -Td2)/np.log(Td1/Td2)
        return Tlm

    def discretized_equations(self,x):

        Hh = x[:self.n]
        Hc = x[self.n:]
        Rh = np.zeros(self.n)
        Rc = np.zeros(self.n)

        for i in range(self.n):
            if i == 0:
                Hh_in = self.primary_hotleg
                Hc_in = self.secondary_coldleg
            else:
                Hh_in = Hh[i-1]
                Hc_in = Hc[i-1]

            try:
                Th2 = water_temperature(Hh[i], self.P_primary)
                Tc2 = water_temperature(Hc[i], self.P_secondary)
                Th1 = water_temperature(Hh_in, self.P_primary)
                Tc1 = water_temperature(Hc_in, self.P_secondary)
                dT_in = Th1-Tc1
                dT_out = Th2-Tc2

            except Exception:
                print(f"Failed at cell {i}")
                print(f"Hot:  P={self.P_primary}, h={Hh[i]}")
                print(f"Cold: P={self.P_secondary}, h={Hc[i]}")
                raise

            q = self.ua*0.5*(dT_in+dT_out)
  
            Rh[i] = self.mh *  (Hh_in - Hh[i]) - q
            Rc[i] = self.mc *  (Hc_in - Hc[i]) + q

        return np.concatenate([Rh, Rc])

    def initial_values(self):
        #inital guess

        Hh = np.linspace(self.primary_hotleg,
                         self.primary_coldleg,
                         self.n)
        Hc = np.linspace(self.secondary_coldleg,
                         self.secondary_hotleg,
                         self.n)

        # for i in range(self.n):
        #     Th = water_temperature(Hh[i], self.P_primary)
        #     Tc = water_temperature(Hc[i], self.P_secondary)
        #     print('Hot T:', Th-273.15, ' h: ', Hh[i])
        #     print('Cold T:', Tc-273.15, ' h: ', Hc[i])
        #     print("dT:", Th - Tc)

        x0 = np.concatenate([Hh, Hc])

        solution = root(self.discretized_equations, x0,method='hybr')

        self.Hh = solution.x[:self.n]
        self.Hc = solution.x[self.n:]
        print(self.Hh)
        print(self.Hc)

        return self.Hh,self.Hc

    def heat_flux(self):
        Q = 0
        for i in range(self.n):
            if i ==0:
                Th = water_temperature(0.5*(self.primary_hotleg+self.Hh[i]), self.P_primary)
                Tc = water_temperature(0.5*(self.secondary_coldleg+self.Hc[i]), self.P_secondary)
            else:
                Th = water_temperature(0.5*(self.Hh[i-1]+self.Hh[i]), self.P_primary)
                Tc = water_temperature(0.5*(self.Hc[i-1]+self.Hc[i]), self.P_secondary)
            
            q = self.ua*(Th-Tc)
            Q += q

        return Q


# standard steamgenerator parameters pwr
N = 20 # number of elements
# primary side
P_primary = 15.5
T_primary_in = 315 + 273.15
T_primary_out = 285 + 273.15
# Secondary side
P_secondary = 6
T_secondary_in = 220 + 273.15
T_secondary_out = 275.6 + 273.15

# Heat capacity
UA = 45.5

#mass flow assuming Q = 1000
h1 = water_enthalpy(T_primary_in, P_primary)
h2 = water_enthalpy(T_primary_out, P_primary)
h3 = water_enthalpy(T_secondary_in, P_secondary)
h4 = water_enthalpy(T_secondary_out, P_secondary)

print(h1,h2,h3,h4)

mh = 1000/(h1-h2)
mc = 1000/(h4-h3)
print(mh)
print(mc)
steamgenerator = heatExchanger(UA=UA,
                               Th_i = T_primary_in,
                               Th_o = T_primary_out,
                               Tc_i = T_secondary_in,
                               Tc_o = T_secondary_out,
                               mh = mh,
                               mc = mc,
                               n = N,
                               P_primary = P_primary,
                               P_secondary = P_secondary)

steamgenerator.initial_values()

Q = steamgenerator.heat_flux()

print(Q)