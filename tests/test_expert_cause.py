"""Independent finite differences for the routing derivative; no local torch."""
import math,unittest

def mix(z,e):
    g=[math.exp(x-max(z)) for x in z];g=[x/sum(g) for x in g]
    m=sum(a*b for a,b in zip(g,e));return .5*math.tanh(m),g,m

class DerivativeTests(unittest.TestCase):
    def test_gate_and_expert_derivatives(self):
        for z in ([1.,-2.,.5],[-4.,-3.,4.]):
            e=[.4,-.7,1.2];value,g,m=mix(z,e);factor=.5*(1-math.tanh(m)**2)
            for j in range(3):
                for variable,expected in [('z',factor*g[j]*(e[j]-m)),('e',factor*g[j])]:
                    a=list(z if variable=='z' else e);b=list(a);a[j]+=1e-5;b[j]-=1e-5
                    actual=((mix(a,e)[0]-mix(b,e)[0]) if variable=='z' else (mix(z,a)[0]-mix(z,b)[0]))/2e-5
                    self.assertAlmostEqual(actual,expected,places=9)
    def test_zero_experts_have_no_gate_loss_derivative(self):
        for z in ([0.,0.,0.],[2.,-1.,4.]):
            value,g,m=mix(z,[0.,0.,0.]);self.assertEqual(value,0.)
            for j in range(3):
                changed=list(z);changed[j]+=1.;self.assertEqual(mix(changed,[0.,0.,0.])[0],0.)

if __name__=='__main__':unittest.main()
