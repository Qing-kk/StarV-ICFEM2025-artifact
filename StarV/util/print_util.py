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
This module contains a function to print seperate lane.
Yuntao Li, 2/8/2024
"""

def print_util(*headings):
    for i, heading in enumerate(headings, start=1):
        if heading == 'h1':
            print('\n' + '=' * 80 + '\n')
        elif heading == 'h2':
            print('\n' + '=' * 60 + '\n')
        elif heading == 'h3':
            print('\n' + '=' * 40 + '\n')
        elif heading == 'h4':
            print('\n' + '=' * 20 + '\n')
        else:
            print('Invalid heading:', heading)

# Example usage
# print_util('h1')

