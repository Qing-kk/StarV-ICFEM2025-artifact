#########################################################################
##   This file is part of the StarV Tool                               ##
##                                                                     ##
##   Copyright (c) 2025, V2A2                                          ##
##                                                                     ##
##     See CONTRIBUTORS for all author contacts and affiliations.      ##
##     Main Developers:                                                ##
##          Hoang Dung Tran (dtran30@unl.edu), UNL                     ##
##          Sung Woo Choi (schoi9@unl.edu), UNL                        ##
##          Yuntao Li (yli120@unl.edu), UNL                            ##
##          Qing Liu (qliu15@unl.edu), UNL                             ##
##                                                                     ##
##     This program is licensed under the BSD 3-Clause License,        ##
##        contained in the LICENCE file in this directory.             ##
##                                                                     ##
#########################################################################
"""
Concatenate Layer Class
Sung Woo Choi, 06/07/2023
"""

import copy
import numpy as np

class ConcatenateLayer(object):
    """ ConcatenateLayer class
        Author: Sung Woo Choi
        Date: 06/07/2023
    """

    @staticmethod
    def evaluate(x, axis=None):
        """ concatenates a list of numpy arrays, x """
        return np.concatenate(x, axis=axis)
    
    @staticmethod
    def reach(in_sets, method=None, lp_solver='gurobi', pool=None, RF=0.0, DR=0, show=False):
        """ main concatenate layer method 
            Args:
                @in_sets: a list of input sets (SparseStar)

            Return:
                @S: concatenated reachable set
        """

        S = copy.deepcopy(in_sets[0])
        for i in range(1, len(in_sets)):
            S = S.concatenate(in_sets[i])
        return [S]
