from iapws import IAPWS95
import numpy as np
import matplotlib.pyplot as plt

from scipy.optimize import root

# TODO:
# initialize a heat exchanger object
# calculate heat flow according to logarithmic mean temperature difference
# calculate heatflow according to discretized equations for N=2,5,10, 20
# see if discretized equations converges on analytical value
# implement temporal part of discretized equations


class heatExchanger:
    def __init__(self, UA,Th_i,Th_o,Tc_i,Tc_o, mh, mc, n,P_primary,P_secondary):
        self.UA = UA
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

        self.primary_hotleg = IAPWS95(T=self.Th_i,P=P_primary)
        self.primary_coldleg = IAPWS95(T=self.Th_o,P=P_primary)
        self.secondary_hotleg = IAPWS95(T=self.Tc_i,P=P_secondary)
        self.secondary_coldleg = IAPWS95(T=self.Tc_o,P=P_secondary)


    def meanlog(self):
        Td1 = self.Th_o -self.Tc_o
        Td2 = self.Th_i -self.Tc_i
        self.Tlm = (Td1 -Td2)/np.log(Td1/Td2)
        return self.Tlm

    def discretized_equations(self,x):

        Hh = x[:self.n]
        Hc = x[self.n:]
        Rh = np.zeros(self.n)
        Rc = np.zeros(self.n)

        for i in range(self.n):
            if i == 0:
                Hh_in = self.primary_hotleg.h
                Hc_in = self.secondary_coldleg.h
            else:
                Hh_in = Hh[i-1]
                Hc_in = Hc[i-1]

            Th = IAPWS95(h=Hh[i],P=self.P_primary).T
            Tc = IAPWS95(h=Hc[i],P=self.P_secondary).T

            q = self.ua*(Th-Tc)
  
            Rh[i] = self.mh *  (Hh_in - Hh[i]) - q
            Rc[i] = self.mc *  (Hc_in - Hc[i]) + q

        return np.concatenate([Rh, Rc])

    def initial_values(self):
        #inital guess

        Hh = np.linspace(self.primary_hotleg.h,
                         self.primary_coldleg.h,
                         self.n)
        Hc = np.linspace(self.secondary_coldleg.h,
                         self.secondary_hotleg.h,
                         self.n)

        x0 = np.concatenate([Hh, Hc])
        print(x0)

        solution = root(self.discretized_equations, x0)

        self.Hh = solution.x[:self.n]
        self.Hc = solution.x[self.n:]

        return self.Hh,self.Hc

    def heat_flux(self):
        Q = 0
        for i in range(self.n):
            Th = IAPWS95(h=self.Hh[i],P=self.P_primary).T
            Tc = IAPWS95(h=self.Hc[i],P=self.P_secondary).T
            
            q = self.ua*(Th-Tc)
            Q += q

        return Q


# standard steamgenerator parameters pwr
N = 5 # number of elements
# primary side
P_primary = 15.5
T_primary_in = 315 + 273.15
T_primary_out = 285 + 273.15
# Secondary side
P_secondary = 6
T_secondary_in = 220 + 273.15
T_secondary_out = 275.6 + 273.15

# Heat capacity
UA = 500

#mass flow assuming Q = 1000
h1 = IAPWS95(T=T_primary_in,P=P_primary).h
h2 = IAPWS95(T=T_primary_out,P=P_primary).h
h3 = IAPWS95(T=T_secondary_in ,P=P_secondary).h
h4 = IAPWS95(T=T_secondary_out ,P=P_secondary).h

print(h1,h2,h3,h4)

mh = 1000/(h1-h2)
mc = 1000/(h3-h4)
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
print(steamgenerator.Hh)
print(steamgenerator.Hc)
Q = steamgenerator.heat_flux()
Q_analytical = steamgenerator.meanlog()*UA

print(Q,Q_analytical)