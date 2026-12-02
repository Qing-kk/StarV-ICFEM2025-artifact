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
Fully Connected Layer Class
Sung Woo Choi, 07/06/2023
Update: 12/01/2026 (merged the legacy ``fullyConnectedLayer`` class into this
module; the former ``StarV/layer/fullyConnectedLayer.py`` differed from this
file only by the capitalisation of its name, which breaks installation on
case-insensitive file systems such as Windows/macOS and on archives extracted
there.)
"""

import torch
import numpy as np
import multiprocessing

class FullyConnectedLayer(object):
    """ FullyConnectedLayer class

        properties: 
            @W: weight matrix
            @b: bias vector
        methods:
            @evaluate: evaluate method
            @reach: reach method
            @rand: random generate a FullyConnectedLayer
    """

    def __init__(self, layer, dtype='float64'):

        if isinstance(layer, list):
            W, b = layer

        elif isinstance(layer, torch.nn.Linear):
            W = layer.weight.data.numpy()
            b = layer.bias.data.numpy()
        else:
            raise Exception('error: unsupported neural network module')

        assert isinstance(W, np.ndarray) or W is None, f'error: weight matrix should be a numpy array or None but received {type(W)}'
        assert isinstance(b, np.ndarray) or b is None, f'error: bias vector should be a numpy array or None but received {type(b)}'
        
        if W is not None and b is not None:
            assert W.shape[0] == b.shape[0], f'error: inconsistent dimension between weight matrix {W.shape} and bias vector {b.shape}'
        
        if W is None:
            self.W = W
        else:
            self.W = W.astype(dtype)
        if b is None:
            self.b = b
        else:
            self.b = b.astype(dtype)
        
        if W is not None:
            self.in_dim = W.shape[1]
            self.out_dim = W.shape[0]
        else:
            self.in_dim = b.shape[0]
            self.out_dim = b.shape[0]

    def __str__(self):
        print('Layer type: {}'.format(self.__class__.__name__))
        print('Weight matrix: {}'.format(self.W))
        print('Bias vector: {}'.format(self.b))
        print('Input dimension: {}'.format(self.in_dim))
        print('Output dimension: {}'.format(self.out_dim))
        print('')
        return '\n'

    def info(self):
        print(self)

    def evaluate(self, x):
        """evaluation on an input vector/array x"""

        assert isinstance(x, np.ndarray), f'error: input vector should be a numpy array but received {type(x)}'
        assert x.shape[0] == self.in_dim or self.in_dim == 1, \
            f'error: inconsistent dimension between the mapping variables {(self.in_dim, self.out_dim)} and input vector {x.shape}'
        
        W = self.W
        b = self.b

        if W is not None and b is not None: 
            if x.ndim == 1:
                return np.matmul(W, x) + b
            else:
                return np.matmul(W, x) + b[:, np.newaxis]
        
        elif W is not None:
			#if x.shape[:2] == self.W.shape[:2]:
            if x.ndim == self.W.ndim:
                return W * x 
        
            return np.matmul(W, x)

        elif b is not None:

            if x.ndim > 1:
                return x + np.expand_dims(b, axis=tuple(np.arange(x.ndim-b.ndim)+b.ndim))
            
            return x + b
        
            
        return x
        

    @staticmethod
    def rand(in_dim, out_dim):
        """ Random generate a FullyConnectedLayer"""

        W = np.random.rand(out_dim, in_dim)
        b = np.random.rand(out_dim)

        return FullyConnectedLayer(layer=[W, b])

    def reachExactSingleInput(self, In):
        return In.affineMap(self.W, self.b)
        
    def reach(self, inputSet, method=None, lp_solver='gurobi', pool=None, RF=0.0, DR=0, show=False):
        """main reachability method
           Args:
               @inputSet: a list of input set (Star, ProbStar, or SparseStar)
               @pool: parallel pool: None or multiprocessing.pool.Pool
               @RF: relaxation factor
               @DR: depth reduction; maximum depth allowed for predicate variables
               
            Return: 
               @R: a list of reachable set
            Unused inputs: method, lp_solver, RF (relaxation factor), DR (depth reduction)

        """

        if isinstance(inputSet, list):
            S = []
            if pool is None:
                for i in range(0, len(inputSet)):
                    S.append(self.reachExactSingleInput(inputSet[i]))
            elif isinstance(pool, multiprocessing.pool.Pool):
                S = S + pool.map(self.reachExactSingleInput, inputSet)
            else:
                raise Exception('error: unknown/unsupport pool type')         

        else:
            S = self.reachExactSingleInput(inputSet)
                
        return S


class fullyConnectedLayer(FullyConnectedLayer):
    """Legacy fully connected layer (Dung Tran, 9/9/2022).

    This class keeps the original ``fullyConnectedLayer(W, b)`` constructor
    signature so that older models, loaders and tests keep working.  It is a
    thin subclass of :class:`FullyConnectedLayer`; both classes implement the
    same affine map ``y = W x + b`` and the same ``reach`` method.

    properties:
        @W: weight matrix (numpy array, out_dim x in_dim)
        @b: bias vector (numpy array, out_dim)
    methods:
        @evaluate: evaluate method
        @reach: reach method
        @rand: random generate a fullyConnectedLayer
    """

    def __init__(self, W, b, dtype='float64'):
        assert isinstance(W, np.ndarray), 'error: weight matrix should be a numpy array'
        assert isinstance(b, np.ndarray), 'error: bias vector should be a numpy array'
        assert W.shape[0] == b.shape[0], 'error: inconsistent dimension between weight matrix and bias vector'
        super().__init__(layer=[W, b], dtype=dtype)

    @staticmethod
    def rand(in_dim, out_dim):
        """Random generate a fullyConnectedLayer"""
        W = np.random.rand(out_dim, in_dim)
        b = np.random.rand(out_dim)
        return fullyConnectedLayer(W, b)
