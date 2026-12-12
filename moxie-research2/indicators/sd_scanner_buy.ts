# Supply & Demand SCANNER — BUY (Demand Zone Breakout)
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

# Demand breakout (BUY signals)
def RBR = RB[1] and c > o and h >= Highest(h[1], 2);
def RBBR = RBB[1] and c > o and h >= Highest(h[1], 3);
def DBR = DB[1] and c > o and h >= Highest(h[1], 1);
def DBBR = DBB[1] and c > o and h >= Highest(h[1], 3);

# Signal: current bar OR within last 2 bars (still in zone)
plot scan = RBR or DBR or RBBR or DBBR
         or RBR[1] or DBR[1] or RBBR[1] or DBBR[1]
         or RBR[2] or DBR[2] or RBBR[2] or DBBR[2];
