# Inside Candle — Watchlist Column
#
# State machine output (string):
#   "—"            no setup
#   "INSIDE x N"   inside candle(s) forming, N consecutive
#   "BUY TRIG"     trigger candle just closed above mother high
#   "SELL TRIG"    trigger candle just closed below mother low
#   "BUY RETEST"   price returned to box after buy trigger
#   "SELL RETEST"  price returned to box after sell trigger

input boxExtendBars = 30;

def prevBodyTop = Max(open[1], close[1]);
def prevBodyBot = Min(open[1], close[1]);
def isInside = if close <= prevBodyTop and close >= prevBodyBot then 1 else 0;

def insideRun = if isInside[1] then insideRun[1] + 1 else 0;
def motherIdx = insideRun + 1;
def motherHigh = GetValue(high, motherIdx);
def motherLow  = GetValue(low,  motherIdx);

def haveSetup = insideRun >= 1 and !IsNaN(motherHigh) and !IsNaN(motherLow);
def triggerBuy  = haveSetup and close > motherHigh;
def triggerSell = haveSetup and close < motherLow;

rec boxTop;
rec boxBot;
rec boxAge;
rec boxDir;
rec retested;

if (triggerBuy) {
    boxTop = motherHigh;
    boxBot = motherLow;
    boxAge = 0;
    boxDir = 1;
    retested = 0;
} else if (triggerSell) {
    boxTop = motherHigh;
    boxBot = motherLow;
    boxAge = 0;
    boxDir = -1;
    retested = 0;
} else if (boxDir[1] != 0 and boxAge[1] < boxExtendBars) {
    boxTop = boxTop[1];
    boxBot = boxBot[1];
    boxAge = boxAge[1] + 1;
    boxDir = boxDir[1];
    retested = if retested[1] or (high >= boxBot and low <= boxTop) then 1 else 0;
} else {
    boxTop = Double.NaN;
    boxBot = Double.NaN;
    boxAge = 0;
    boxDir = 0;
    retested = 0;
}

# ─── Output column ───
AddLabel(yes,
    if triggerBuy then "BUY TRIG"
    else if triggerSell then "SELL TRIG"
    else if boxDir == 1 and retested then "BUY RETEST"
    else if boxDir == -1 and retested then "SELL RETEST"
    else if isInside then "INSIDE x" + (insideRun + 1)
    else "—",
    if triggerBuy or (boxDir == 1 and retested) then Color.GREEN
    else if triggerSell or (boxDir == -1 and retested) then Color.RED
    else if isInside then Color.YELLOW
    else Color.GRAY);

# Background tint for the cell
AssignBackgroundColor(
    if triggerBuy or (boxDir == 1 and retested) then Color.DARK_GREEN
    else if triggerSell or (boxDir == -1 and retested) then Color.DARK_RED
    else if isInside then Color.DARK_ORANGE
    else Color.CURRENT);
