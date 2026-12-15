
def rotational_function(config=None):
	rotational_reactionary_multiplier = config['parameters']['at_gate']['rotational']['rotational_reactionary_multiplier']
	non_rotational_reactionary_multiplier = 1-rotational_reactionary_multiplier
	m = config['parameters']['at_gate']['rotational']['m']
	c = config['parameters']['at_gate']['rotational']['c']

	return rotational_reactionary_multiplier, non_rotational_reactionary_multiplier, m, c

def rotational_cap(config=None):

	narrowbody_cap = config['parameters']['at_gate']['rotational']['narrowbody_cap']
	widebody_cap = config['parameters']['at_gate']['rotational']['widebody_cap']

	return narrowbody_cap, widebody_cap

def W_base_split(config=None):


	W_base_split2 = config['parameters']['at_gate']['rotational']['W_base_split2']
	W_base_split1 = 1-W_base_split2

	return W_base_split1,W_base_split2
