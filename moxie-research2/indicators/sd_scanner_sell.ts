# Supply & Demand SCANNER — SELL (Supply Zone Breakout)
# Use in TOS Scanner: Add as Custom Study filter, set "is true"
# Change aggregation period to scan different timeframes

input agg = AggregationPeriod.FIFTEEN_MIN;

def h = high(period = agg);
def l = low(period = agg);
def o = open(period = agg);
def c = close(period = agg);

# Initial moves
def R = h[1] < h and c > o;
def D = l[1] > l and c < o;

# Base
def RB = R[1] and o[1] <= c and c <= c[1];
def RBB = RB[1] and o[2] <= c and c <= c[2];
def DB = D[1] and o[1] >= c and c >= c[1];
def DBB = DB[1] and o[2] <= c and c >= c[2];

# Supply breakout (SELL signals)
def DBD = DB[1] and c < o and l <= Lowest(l[1], 2);
def DBBD = DBB[1] and c < o and l <= Lowest(l[1], 3);
def RBD = RB[1] and c < o and l <= Lowest(l[1], 1);
def RBBD = RBB[1] and c < o and l <= Lowest(l[1], 3);

# Signal: current bar OR within last 2 bars (still in zone)
plot scan = DBD or RBD or DBBD or RBBD
         or DBD[1] or RBD[1] or DBBD[1] or RBBD[1]
         or DBD[2] or RBD[2] or DBBD[2] or RBBD[2];
