# Inside Candle Scanner for TOS
# Finds stocks where the current bar closed inside the previous bar's body
# Usage: TOS > Scan > Stock Hacker > Add Study Filter > Custom > paste this
# Set filter to: "is true"

input agg = AggregationPeriod.DAY;

def c = close(period = agg);
def o = open(period = agg);
def prevBodyTop = Max(open(period = agg)[1], close(period = agg)[1]);
def prevBodyBot = Min(open(period = agg)[1], close(period = agg)[1]);

# Current close is inside previous candle's body
plot scan = c <= prevBodyTop and c >= prevBodyBot;
