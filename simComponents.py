from iapws import IAPWS97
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

        self.primary_hotleg = IAPWS97(T=self.Th_i,P=P_primary)
        self.primary_coldleg = IAPWS97(T=self.Th_o,P=P_primary)
        self.secondary_hotleg = IAPWS97(T=self.Tc_o,P=P_secondary)
        self.secondary_coldleg = IAPWS97(T=self.Tc_i,P=P_secondary)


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
                Hh_in = self.primary_hotleg.h
                Hc_in = self.secondary_coldleg.h
            else:
                Hh_in = Hh[i-1]
                Hc_in = Hc[i-1]

            try:
                Th = IAPWS97(h=Hh[i], P=self.P_primary).T
                Tc = IAPWS97(h=Hc[i], P=self.P_secondary).T

            except Exception:
                print(f"Failed at cell {i}")
                print(f"Hot:  P={self.P_primary}, h={Hh[i]}")
                print(f"Cold: P={self.P_secondary}, h={Hc[i]}")
                raise

            q = self.ua*(Th-Tc)
            # print(i, " dT:", Th - Tc)
  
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

        # for i in range(self.n):
        #     Th = IAPWS97(h=Hh[i], P=self.P_primary).T
        #     Tc = IAPWS97(h=Hc[i], P=self.P_secondary).T
        #     print('Hot T:', Th-273.15, ' h: ', Hh[i])
        #     print('Cold T:', Tc-273.15, ' h: ', Hc[i])
        #     print("dT:", Th - Tc)

        x0 = np.concatenate([Hh, Hc])

        solution = root(self.discretized_equations, x0)

        self.Hh = solution.x[:self.n]
        self.Hc = solution.x[self.n:]

        return self.Hh,self.Hc

    def heat_flux(self):
        Q = 0
        for i in range(self.n):
            Th = IAPWS97(h=self.Hh[i],P=self.P_primary).T
            Tc = IAPWS97(h=self.Hc[i],P=self.P_secondary).T
            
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
UA = 50

#mass flow assuming Q = 1000
h1 = IAPWS97(T=T_primary_in,P=P_primary).h
h2 = IAPWS97(T=T_primary_out,P=P_primary).h
h3 = IAPWS97(T=T_secondary_in ,P=P_secondary,x=0).h
h4 = IAPWS97(T=T_secondary_out ,P=P_secondary,x=1).h

print(h1,h2,h3,h4)

mh = 1000/(h1-h2)
mc = 1000/(h4-h3)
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