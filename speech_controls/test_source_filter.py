import unittest
import numpy as np
from speech_controls.source_filter import coefficients,filter_signal,excitation,fit_all_pole

class SourceFilter(unittest.TestCase):
    def test_stable_poles_retain_requested_angles_and_widths(self):
        f=[500,1500,2500];b=[70,100,140]
        for target,width,(gain,a,c) in zip(f,b,coefficients(f,b)):
            roots=np.roots([1,-a,-c]);pole=next(z for z in roots if z.imag>0)
            self.assertAlmostEqual(np.angle(pole)*16000/(2*np.pi),target,places=8)
            self.assertAlmostEqual(-np.log(abs(pole))*16000/np.pi,width,places=8)
            self.assertLess(abs(pole),1)

    def test_filter_matches_direct_sixth_order_recurrence(self):
        source=np.random.default_rng(19).normal(size=1000);f=[500,1500,2500];b=[70,100,140]
        denominator=np.array([1.]);gain=1.
        for g,a,c in coefficients(f,b):denominator=np.convolve(denominator,[1,-a,-c]);gain*=g
        direct=np.zeros_like(source)
        for n,x in enumerate(source):direct[n]=gain*x-sum(denominator[k]*direct[n-k] for k in range(1,min(n,6)+1))
        np.testing.assert_allclose(filter_signal(source,f,b),direct,atol=1e-12,rtol=1e-9)

    def test_parameter_fit_receives_waveform_without_true_parameters(self):
        audio=filter_signal(excitation('noise',None,2.,71001),[500,1500,2500],[70,100,140])[4000:]
        fit=fit_all_pole(audio)
        self.assertTrue(fit['valid_three_stable_pairs'])
        self.assertLess(max(abs(np.array(fit['estimated_centers_hz'])-[500,1500,2500])),50)
        with self.assertRaises(ValueError):coefficients([500,1500,9000],[70,100,140])

if __name__=='__main__':unittest.main()
