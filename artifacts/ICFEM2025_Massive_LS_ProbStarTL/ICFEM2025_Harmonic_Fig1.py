import os
import sys
# run against this checkout even when StarV is not pip-installed
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')))
import os
import math
import numpy as np
from matplotlib import pyplot as plt
from StarV.set.star import Star
from StarV.set.probstar import ProbStar
from StarV.util.plot import plot_probstar_signal_contour
from StarV.verifier.verifier import checkSafetyProbStar
from StarV.verifier.krylov_func.simKrylov_with_projection import simReachKrylov as sim3


def run_harmonic():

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
    R,_ = sim3(A,X0_probstar,h, N, m,samples,tolerance,target_error=target_error,initial_space=initial_space,output_space=output_space,use_arnoldi = True,use_init_space=False)

    return R

def generate_figure_1():

    print('\n\n=====================================================')
    print('Harmonic example reachability')
    print('=====================================================')

    R = run_harmonic()

    # plot ProbStar signal and save to file --- generate figure_1a
    cur_path = os.path.dirname(__file__)
    plot_probstar_signal_contour(R,show=None)
    plt.savefig(cur_path+"/Figure_1a.png")
    print("\nFigure_1a has been generated and saved to 'artifacts/ICFEM2025_Massive_LS_ProbStarTL/Figure_1a.png'")


    # plot unsafe ProbStar signal and save to file --- generate figure_1b
    unsafe_mat = np.array([[-1,0]])
    unsafe_vec =np.array([-4])
    P = []  # unsafe output set

    # handle one output constraints
    for i in range(1,len(R)):
        P1,prob1 = checkSafetyProbStar(unsafe_mat, unsafe_vec,R[i])
        if prob1 > 0 and not P1.isEmptySet():
            P.append(P1)

    plot_probstar_signal_contour(P,show=None)
    plt.savefig(cur_path+"/Figure_1b.png")
    print("Figure_1b has been generated and saved to 'artifacts/ICFEM2025_Massive_LS_ProbStarTL/Figure_1b.png'")

    return

if __name__ == '__main__':

    # generate figure_1: Computation of the ProbStar signal and the probability of satisfying the unsafe condition x ≥ 4.
    generate_figure_1()
