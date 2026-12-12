# Supply & Demand Multi-Timeframe Watchlist Column
# Shows signals across 5m, 15m, 1H, Daily in one column
# Format: "B" = Buy, "S" = Sell, "." = nothing
# Example output: "B.S." means Buy on 5m, nothing on 15m, Sell on 1H, nothing on Daily

# ─── 5 MIN ───
def h5 = high(period = AggregationPeriod.FIVE_MIN);
def l5 = low(period = AggregationPeriod.FIVE_MIN);
def o5 = open(period = AggregationPeriod.FIVE_MIN);
def c5 = close(period = AggregationPeriod.FIVE_MIN);

def R5 = h5[1] < h5 and c5 > o5;
def D5 = l5[1] > l5 and c5 < o5;
def RB5 = R5[1] and o5[1] <= c5 and c5 <= c5[1];
def DB5 = D5[1] and o5[1] >= c5 and c5 >= c5[1];
def RBB5 = RB5[1] and o5[2] <= c5 and c5 <= c5[2];
def DBB5 = DB5[1] and o5[2] <= c5 and c5 >= c5[2];

def buy5 = (RB5[1] and c5 > o5 and h5 >= Highest(h5[1], 2)) or
           (DB5[1] and c5 > o5 and h5 >= Highest(h5[1], 1)) or
           (RBB5[1] and c5 > o5 and h5 >= Highest(h5[1], 3)) or
           (DBB5[1] and c5 > o5 and h5 >= Highest(h5[1], 3));
def sell5 = (DB5[1] and c5 < o5 and l5 <= Lowest(l5[1], 2)) or
            (RB5[1] and c5 < o5 and l5 <= Lowest(l5[1], 1)) or
            (DBB5[1] and c5 < o5 and l5 <= Lowest(l5[1], 3)) or
            (RBB5[1] and c5 < o5 and l5 <= Lowest(l5[1], 3));
def buyZone5 = buy5 or buy5[1] or buy5[2];
def sellZone5 = sell5 or sell5[1] or sell5[2];

# ─── 15 MIN ───
def h15 = high(period = AggregationPeriod.FIFTEEN_MIN);
def l15 = low(period = AggregationPeriod.FIFTEEN_MIN);
def o15 = open(period = AggregationPeriod.FIFTEEN_MIN);
def c15 = close(period = AggregationPeriod.FIFTEEN_MIN);

def R15 = h15[1] < h15 and c15 > o15;
def D15 = l15[1] > l15 and c15 < o15;
def RB15 = R15[1] and o15[1] <= c15 and c15 <= c15[1];
def DB15 = D15[1] and o15[1] >= c15 and c15 >= c15[1];
def RBB15 = RB15[1] and o15[2] <= c15 and c15 <= c15[2];
def DBB15 = DB15[1] and o15[2] <= c15 and c15 >= c15[2];

def buy15 = (RB15[1] and c15 > o15 and h15 >= Highest(h15[1], 2)) or
            (DB15[1] and c15 > o15 and h15 >= Highest(h15[1], 1)) or
            (RBB15[1] and c15 > o15 and h15 >= Highest(h15[1], 3)) or
            (DBB15[1] and c15 > o15 and h15 >= Highest(h15[1], 3));
def sell15 = (DB15[1] and c15 < o15 and l15 <= Lowest(l15[1], 2)) or
             (RB15[1] and c15 < o15 and l15 <= Lowest(l15[1], 1)) or
             (DBB15[1] and c15 < o15 and l15 <= Lowest(l15[1], 3)) or
             (RBB15[1] and c15 < o15 and l15 <= Lowest(l15[1], 3));
def buyZone15 = buy15 or buy15[1] or buy15[2];
def sellZone15 = sell15 or sell15[1] or sell15[2];

# ─── 1 HOUR ───
def h60 = high(period = AggregationPeriod.HOUR);
def l60 = low(period = AggregationPeriod.HOUR);
def o60 = open(period = AggregationPeriod.HOUR);
def c60 = close(period = AggregationPeriod.HOUR);

def R60 = h60[1] < h60 and c60 > o60;
def D60 = l60[1] > l60 and c60 < o60;
def RB60 = R60[1] and o60[1] <= c60 and c60 <= c60[1];
def DB60 = D60[1] and o60[1] >= c60 and c60 >= c60[1];
def RBB60 = RB60[1] and o60[2] <= c60 and c60 <= c60[2];
def DBB60 = DB60[1] and o60[2] <= c60 and c60 >= c60[2];

def buy60 = (RB60[1] and c60 > o60 and h60 >= Highest(h60[1], 2)) or
            (DB60[1] and c60 > o60 and h60 >= Highest(h60[1], 1)) or
            (RBB60[1] and c60 > o60 and h60 >= Highest(h60[1], 3)) or
            (DBB60[1] and c60 > o60 and h60 >= Highest(h60[1], 3));
def sell60 = (DB60[1] and c60 < o60 and l60 <= Lowest(l60[1], 2)) or
             (RB60[1] and c60 < o60 and l60 <= Lowest(l60[1], 1)) or
             (DBB60[1] and c60 < o60 and l60 <= Lowest(l60[1], 3)) or
             (RBB60[1] and c60 < o60 and l60 <= Lowest(l60[1], 3));
def buyZone60 = buy60 or buy60[1] or buy60[2];
def sellZone60 = sell60 or sell60[1] or sell60[2];

# ─── DAILY ───
def hD = high(period = AggregationPeriod.DAY);
def lD = low(period = AggregationPeriod.DAY);
def oD = open(period = AggregationPeriod.DAY);
def cD = close(period = AggregationPeriod.DAY);

def RD = hD[1] < hD and cD > oD;
def DD2 = lD[1] > lD and cD < oD;
def RBD2 = RD[1] and oD[1] <= cD and cD <= cD[1];
def DBD2 = DD2[1] and oD[1] >= cD and cD >= cD[1];
def RBBD2 = RBD2[1] and oD[2] <= cD and cD <= cD[2];
def DBBD2 = DBD2[1] and oD[2] <= cD and cD >= cD[2];

def buyD = (RBD2[1] and cD > oD and hD >= Highest(hD[1], 2)) or
           (DBD2[1] and cD > oD and hD >= Highest(hD[1], 1)) or
           (RBBD2[1] and cD > oD and hD >= Highest(hD[1], 3)) or
           (DBBD2[1] and cD > oD and hD >= Highest(hD[1], 3));
def sellD = (DBD2[1] and cD < oD and lD <= Lowest(lD[1], 2)) or
            (RBD2[1] and cD < oD and lD <= Lowest(lD[1], 1)) or
            (DBBD2[1] and cD < oD and lD <= Lowest(lD[1], 3)) or
            (RBBD2[1] and cD < oD and lD <= Lowest(lD[1], 3));
def buyZoneD = buyD or buyD[1] or buyD[2];
def sellZoneD = sellD or sellD[1] or sellD[2];

# ─── COMBINED OUTPUT ───
# Score: +2 = fresh buy, +1 = buy zone, -2 = fresh sell, -1 = sell zone
def score5 = if buy5 then 2 else if buyZone5 then 1 else if sell5 then -2 else if sellZone5 then -1 else 0;
def score15 = if buy15 then 2 else if buyZone15 then 1 else if sell15 then -2 else if sellZone15 then -1 else 0;
def score60 = if buy60 then 2 else if buyZone60 then 1 else if sell60 then -2 else if sellZone60 then -1 else 0;
def scoreD = if buyD then 2 else if buyZoneD then 1 else if sellD then -2 else if sellZoneD then -1 else 0;

# Total confluence score (-8 to +8)
def totalScore = score5 + score15 + score60 + scoreD;

AddLabel(yes,
    (if buy5 then "B" else if sell5 then "S" else if buyZone5 then "b" else if sellZone5 then "s" else ".") +
    (if buy15 then "B" else if sell15 then "S" else if buyZone15 then "b" else if sellZone15 then "s" else ".") +
    (if buy60 then "B" else if sell60 then "S" else if buyZone60 then "b" else if sellZone60 then "s" else ".") +
    (if buyD then "B" else if sellD then "S" else if buyZoneD then "b" else if sellZoneD then "s" else "."),
    if totalScore >= 4 then Color.GREEN
    else if totalScore >= 2 then Color.DARK_GREEN
    else if totalScore <= -4 then Color.RED
    else if totalScore <= -2 then Color.DARK_RED
    else Color.GRAY
);

# Plot the score for sorting in watchlist
plot score = totalScore;
score.AssignValueColor(
    if totalScore >= 4 then Color.GREEN
    else if totalScore >= 2 then Color.DARK_GREEN
    else if totalScore <= -4 then Color.RED
    else if totalScore <= -2 then Color.DARK_RED
    else Color.GRAY
);
