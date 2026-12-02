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
	Apply adversarial attacks for verifying networks
	
	Sung Woo Choi, 10/20/2024
"""
import numpy as np

def brightening_attack(image, delta=0.05, d=240, dtype=np.float32):
    # d is for threshold for brightnening attack
    shape = image.shape
    n = np.prod(shape)
    
    flatten_img = image.reshape(-1)

    lb = flatten_img.copy().astype(dtype)
    ub = flatten_img.copy().astype(dtype)
    for i in range(n):
        if lb[i] >= d:
            lb[i] = 0
            ub[i] *= delta
            
    lb = lb.reshape(shape)
    ub = ub.reshape(shape)
    return lb, ub