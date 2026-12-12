# Inside Candle — Scan Filter
#
# Use in ToS Stock Hacker → Custom → Add study filter → thinkScript editor.
# Set the "scanState" input to choose what you're scanning for.
#
#   1 = INSIDE     (any current inside bar)
#   2 = BUY TRIG   (buy trigger fired this bar)
#   3 = SELL TRIG  (sell trigger fired this bar)
#   4 = BUY RETEST (price returned to buy box)
#   5 = SELL RETEST (price returned to sell box)

input scanState = 2;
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
    boxTop = motherHigh; boxBot = motherLow; boxAge = 0; boxDir = 1;  retested = 0;
} else if (triggerSell) {
    boxTop = motherHigh; boxBot = motherLow; boxAge = 0; boxDir = -1; retested = 0;
} else if (boxDir[1] != 0 and boxAge[1] < boxExtendBars) {
    boxTop = boxTop[1]; boxBot = boxBot[1]; boxAge = boxAge[1] + 1; boxDir = boxDir[1];
    retested = if retested[1] or (high >= boxBot and low <= boxTop) then 1 else 0;
} else {
    boxTop = Double.NaN; boxBot = Double.NaN; boxAge = 0; boxDir = 0; retested = 0;
}

def firstRetestBuy  = boxDir == 1  and retested and !retested[1];
def firstRetestSell = boxDir == -1 and retested and !retested[1];

plot scan =
    if scanState == 1 then isInside
    else if scanState == 2 then triggerBuy
    else if scanState == 3 then triggerSell
    else if scanState == 4 then firstRetestBuy
    else if scanState == 5 then firstRetestSell
    else 0;
