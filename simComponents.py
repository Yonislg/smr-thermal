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
    def __init__(self, UA,Th_i,Th_o,Tc_i,Tc_o, mh, mc, n,cp):
        self.UA = UA
        self.Th_i = Th_i
        self.Th_o = Th_o
        self.Tc_i = Tc_i
        self.Tc_o = Tc_o
        self.mh = mh
        self.mc = mc
        self.n = n
        self.cp = cp


    def meanlog(self):
        self.Td1 = self.Th_o -self.Tc_o
        self.Td2 = self.Th_i -self.Tc_i
        self.Tlm = (self.Td1 -self.Td2)/np.log(self.Td1/self.Td2)
        return self.Tlm

    def discretized_equations(self,x):

        Th = x[:self.n]
        Tc = x[self.n:]
        
        ua = self.UA/self.n
        Rh = np.zeros(self.n)
        Rc = np.zeros(self.n)

        for i in range(self.n):
            if i == 0:
                Th_in = self.Th_i
                Tc_in = self.Tc_i
            else:
                Th_in = Th[i-1]
                Tc_in = Tc[i-1]

            q = ua*Th[i]-Tc[i]
  
            Rh[i] = self.mh * self.cp * (Th_in - Th[i]) - q
            Rc[i] = self.mc * self.cp * (Tc_in - Tc[i]) + q

            return np.concatenate([Rh, Rc])

    def initial_values(self):
        #inital guess
        Th = np.linspace(self.Th_i,self.Th_o,self.n)
        Tc = np.linspace(self.Tc_i,self.Tc_o,self.n)

        x0 = np.concatenate([Th, Tc])

        solution = root(self.discretized_equations, x0)

        return solution




    