# Supply & Demand Watchlist Column
# Shows current signal: BUY (demand/yellow) or SELL (supply/purple)
# Change the aggregation period input to scan different timeframes
# Use multiple copies of this column with different TF settings

input agg = AggregationPeriod.FIFTEEN_MIN;
# Options: AggregationPeriod.MIN, FIVE_MIN, FIFTEEN_MIN, THIRTY_MIN,
#          HOUR, TWO_HOURS, FOUR_HOURS, DAY, WEEK, MONTH

def h = high(period = agg);
def l = low(period = agg);
def o = open(period = agg);
def c = close(period = agg);

# Step 1: Initial moves
def R = h[1] < h and c > o;
def D = l[1] > l and c < o;

# Step 2: Base (consolidation)
def RB = R[1] and o[1] <= c and c <= c[1];
def RBB = RB[1] and o[2] <= c and c <= c[2];
def DB = D[1] and o[1] >= c and c >= c[1];
def DBB = DB[1] and o[2] <= c and c >= c[2];

# Step 3: Breakout — DEMAND (buy) patterns
def RBR = RB[1] and c > o and h >= Highest(h[1], 2);
def RBBR = RBB[1] and c > o and h >= Highest(h[1], 3);
def DBR = DB[1] and c > o and h >= Highest(h[1], 1);
def DBBR = DBB[1] and c > o and h >= Highest(h[1], 3);

# Step 3: Breakout — SUPPLY (sell) patterns
def DBD = DB[1] and c < o and l <= Lowest(l[1], 2);
def DBBD = DBB[1] and c < o and l <= Lowest(l[1], 3);
def RBD = RB[1] and c < o and l <= Lowest(l[1], 1);
def RBBD = RBB[1] and c < o and l <= Lowest(l[1], 3);

# Current bar signal (no lookahead — only confirmed breakout bar)
def isBuy = RBR or DBR or RBBR or DBBR;
def isSell = DBD or RBD or DBBD or RBBD;

# Also check if we're in the base zone (1-2 bars after breakout)
def isBuyZone = isBuy or isBuy[1] or isBuy[2];
def isSellZone = isSell or isSell[1] or isSell[2];

# Column output
AddLabel(yes,
    if isBuy then "BUY"
    else if isSell then "SELL"
    else if isBuyZone then "buy zone"
    else if isSellZone then "sell zone"
    else "---",
    if isBuy then Color.YELLOW
    else if isSell then Color.MAGENTA
    else if isBuyZone then Color.DARK_GREEN
    else if isSellZone then Color.DARK_RED
    else Color.GRAY
);

plot signal = if isBuy then 1 else if isSell then -1
              else if isBuyZone then 0.5 else if isSellZone then -0.5 else 0;

signal.AssignValueColor(
    if isBuy then Color.YELLOW
    else if isSell then Color.MAGENTA
    else if isBuyZone then Color.DARK_GREEN
    else if isSellZone then Color.DARK_RED
    else Color.GRAY
);
