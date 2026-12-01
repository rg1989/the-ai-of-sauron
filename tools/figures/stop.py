"""The two ways a command stops, both a plain sentence for the person who ran it.

Stop      this figure stops here and nothing more is spent on it; the others go on
Refused   (money.py) the whole command stops before it sends anything more
"""


class Stop(Exception):
    pass
