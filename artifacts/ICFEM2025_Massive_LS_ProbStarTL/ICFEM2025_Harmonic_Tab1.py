import os
import sys
# run against this checkout even when StarV is not pip-installed
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')))
import time
import os
import math
import numpy as np
from tabulate import tabulate
from StarV.set.star import Star
from StarV.set.probstar import ProbStar
from StarV.verifier.krylov_func.simKrylov_with_projection import simReachKrylov as sim3
from StarV.spec.dProbStarTL import _ALWAYS_, _EVENTUALLY_, AtomicPredicate, Formula, _LeftBracket_, _RightBracket_, _AND_,_OR_

def run_harmonic( use_arnoldi =True,use_init_space=False):

    A = np.array([[0,1,1,0],[-1,0,1,0],[0,0,0,0],[0,0,0,0]])
    h = math.pi/4
    N = int((math.pi)/h)
    m = 2
    target_error = 1e-9
    tolerance = 1e-9
    samples = 51
    init_state_bounds_list = []
    dims = A.shape[0]
    for dim in range(dims):
        if dim == 0:
            lb = -6
            ub = -5
        elif dim == 1:
            lb = 0
            ub = 1
        elif dim == 2:
            lb = 0.5
            ub = 0.5
        elif dim == 3:
            lb = 0.5
            ub = 0.5
        else:
            raise RuntimeError('Unknown dimension: {}'.format(dim))

        init_state_bounds_list.append((lb, ub))

    init_state_bounds_array = np.array(init_state_bounds_list)

    init_state_lb = init_state_bounds_array[:, 0]
    init_state_ub = init_state_bounds_array[:, 1]

    X0 = Star(init_state_lb,init_state_ub)

    # create initial input Probstar set
    mu_U = 0.5*(X0.pred_lb + X0.pred_ub)
    a  = 3
    sig_U = (X0.pred_ub-mu_U )/a
    epsilon = 1e-10
    sig_U = np.maximum(sig_U, epsilon)
    Sig_U = np.diag(np.square(sig_U))
    X0_probstar = ProbStar(X0.V, X0.C, X0.d,mu_U, Sig_U,X0.pred_lb,X0.pred_ub)

    # parameters
    h = math.pi/4
    time_bound = math.pi
    N = int (time_bound/ h)
    m = 2
    target_error = 1e-6
    samples = 51
    tolerance = 1e-9

    # define output and initial spaces
    output_space= np.array([[1,0,0,0],[0,1,0,0]])
    initial_space = X0_probstar.V

    # compute ProbStar signal (a sequence of reachable sets)
    reach_start_time = time.time()
    R,_ = sim3(A,X0_probstar,h, N, m,samples,tolerance,target_error=target_error,initial_space=initial_space,output_space=output_space,use_arnoldi = use_arnoldi,use_init_space=use_init_space)
    reach_time_duration = time.time() - reach_start_time

    # create temporal specifications
    AND = _AND_()
    OR = _OR_()
    lb = _LeftBracket_()
    rb = _RightBracket_()

    A1 = np.array([-1., 0.])
    b1 = np.array([-4])
    P1 = AtomicPredicate(A1,b1)

    EVOT =_EVENTUALLY_(0,4)
    EVOT1 =_EVENTUALLY_(2,3)
    AWOT1 = _ALWAYS_(1,2)

    A3 = np.array([-1.,0])
    b3 = np.array([-4])
    P3 = AtomicPredicate(A3,b3)

    A4 = np.array([1,0])
    b4 = np.array([4])
    P4 = AtomicPredicate(A4,b4)

    specs =[]
    spec = Formula([EVOT,P1])
    spec1 = Formula([AWOT1,lb,P4,OR,lb,EVOT1,P1,rb,rb])
    specs =[spec,spec1]

    checking_time = []
    data=[]

    # verification using ProbStarTL
    for i in range(0,len(specs)):
        check_start = time.time()
        spec = specs[i]
        print('\n==================Specification{}====================: '.format(i))
        spec.print()
        DNF_spec = spec.getDynamicFormula()
        Nadnf = DNF_spec.length
        print('Length of abstract DNF_spec = {}'.format(DNF_spec.length))
        _,p_max, p_min,Ncdnf = DNF_spec.evaluate(R)
        end = time.time()
        checking_time = end -check_start
        print("p_min:",p_min)
        print("p_max:",p_max)
        verify_time=checking_time + reach_time_duration
        data.append(["Harmonic",i,Nadnf,Ncdnf,p_min,p_max, reach_time_duration,checking_time,verify_time])

    print(tabulate(data,headers=[ "Model","spec","prob-Min","prob-Max", "tr","tc","tv"],tablefmt='latex'))

    return data

def generate_table_1():

    print('=====================================================')
    print('Harmonic example verification')
    print('=====================================================')

    data = run_harmonic()

    # save verification results
    cur_path = os.path.dirname(__file__)

    with open(cur_path+"/Table_1_Harmonic_results.tex", "w") as f:
        print(tabulate(data, headers=["Model","spec","Nadnf","Ncdnf","prob-Min","prob-Max", "tr","tc","tv"], tablefmt='latex'), file=f)

    print("\nTable_1 has been generated and saved to 'artifacts/ICFEM2025_Massive_LS_ProbStarTL/Table_1_Harmonic_results.tex'")

    return

if __name__ == '__main__':

    # generate table_1: Verification results of Harmonic example.
    generate_table_1()
