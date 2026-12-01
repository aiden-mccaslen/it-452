import smogon_stats as ss
import pandas as pd

usage = ss.load_lite("usage").collect()

print(usage)

