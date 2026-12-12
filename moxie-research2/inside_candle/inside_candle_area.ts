# Inside Candle Area — ThinkorSwim Study
#
# Mother (1st) → 1+ inside candles (2nd) → trigger (3rd) closes outside mother range.
# Box = full range of mother + ALL inside candles (extended to include any wicks
# that exceed mother).
# Retest = price returns to box AFTER it has fully left.
# Note: ToS only renders the most recent box state. Use the Pine version for
#       multi-box history.

declare upper;

input maxInsideBars = 5;
input boxExtendBars = 50;

DefineGlobalColor("Buy",    Color.GREEN);
DefineGlobalColor("Sell",   Color.RED);
DefineGlobalColor("Inside", Color.YELLOW);

# ─── Inside detection ───
def prevBodyTop = Max(open[1], close[1]);
def prevBodyBot = Min(open[1], close[1]);
def isInside = if close <= prevBodyTop and close >= prevBodyBot then 1 else 0;

AssignPriceColor(if isInside then GlobalColor("Inside") else Color.CURRENT);

# ─── Inside run ENDING on prior bar ───
def insideRun = if isInside[1] then insideRun[1] + 1 else 0;
def motherIdx = insideRun + 1;
def motherHigh = GetValue(high, motherIdx);
def motherLow  = GetValue(low,  motherIdx);

# ─── Running max/min over mother+insides (frozen on non-inside bars) ───
# Updated only while bars are part of an inside sequence.
def extTop = if isInside and !isInside[1] then Max(high[1], high)
             else if isInside then Max(extTop[1], high)
             else extTop[1];
def extBot = if isInside and !isInside[1] then Min(low[1], low)
             else if isInside then Min(extBot[1], low)
             else extBot[1];

# ─── Suppress repeat triggers within same run ───
rec triggeredThisRun = if insideRun == 0 then 0
                       else if triggerBuy or triggerSell then 1
                       else triggeredThisRun[1];

def haveSetup   = insideRun >= 1 and motherIdx <= maxInsideBars + 1
                  and !IsNaN(motherHigh) and !IsNaN(motherLow);
def triggerBuy  = haveSetup and !triggeredThisRun[1] and close > motherHigh;
def triggerSell = haveSetup and !triggeredThisRun[1] and close < motherLow;

# ─── Box state (single most-recent box) ───
rec boxTop;
rec boxBot;
rec boxAge;
rec boxDir;
rec leftBox;
rec retested;

if (triggerBuy) {
    boxTop = extTop;
    boxBot = extBot;
    boxAge = 0;
    boxDir = 1;
    leftBox = 0;
    retested = 0;
} else if (triggerSell) {
    boxTop = extTop;
    boxBot = extBot;
    boxAge = 0;
    boxDir = -1;
    leftBox = 0;
    retested = 0;
} else if (boxDir[1] != 0 and boxAge[1] < boxExtendBars
           and !((boxDir[1] == 1 and close[1] < boxBot[1] and leftBox[1])
              or (boxDir[1] == -1 and close[1] > boxTop[1] and leftBox[1]))) {
    boxTop = boxTop[1];
    boxBot = boxBot[1];
    boxAge = boxAge[1] + 1;
    boxDir = boxDir[1];
    # Has price left the box in the trigger direction?
    #   buy box → low above top;  sell box → high below bot
    leftBox = if leftBox[1]
              or (boxDir[1] == 1  and low  > boxTop[1])
              or (boxDir[1] == -1 and high < boxBot[1]) then 1 else 0;
    # Retest = touch back inside AFTER having left
    retested = if retested[1] then 1
               else if leftBox and (high >= boxBot[1] and low <= boxTop[1]) then 1
               else 0;
} else {
    boxTop = Double.NaN;
    boxBot = Double.NaN;
    boxAge = 0;
    boxDir = 0;
    leftBox = 0;
    retested = 0;
}

def firstRetest = retested and !retested[1];

# ─── Plot box edges ───
plot BoxTop = if boxDir != 0 then boxTop else Double.NaN;
plot BoxBot = if boxDir != 0 then boxBot else Double.NaN;
BoxTop.SetPaintingStrategy(PaintingStrategy.HORIZONTAL);
BoxBot.SetPaintingStrategy(PaintingStrategy.HORIZONTAL);
BoxTop.SetLineWeight(2);
BoxBot.SetLineWeight(2);
BoxTop.AssignValueColor(if boxDir == 1 then GlobalColor("Buy") else GlobalColor("Sell"));
BoxBot.AssignValueColor(if boxDir == 1 then GlobalColor("Buy") else GlobalColor("Sell"));
BoxTop.HideBubble();
BoxBot.HideBubble();

AddCloud(BoxTop, BoxBot, GlobalColor("Buy"), GlobalColor("Sell"));

# ─── Trigger arrows ───
plot BuyArrow  = if triggerBuy  then low  - TickSize() * 5 else Double.NaN;
plot SellArrow = if triggerSell then high + TickSize() * 5 else Double.NaN;
BuyArrow.SetPaintingStrategy(PaintingStrategy.ARROW_UP);
SellArrow.SetPaintingStrategy(PaintingStrategy.ARROW_DOWN);
BuyArrow.AssignValueColor(GlobalColor("Buy"));
SellArrow.AssignValueColor(GlobalColor("Sell"));
BuyArrow.HideBubble();
SellArrow.HideBubble();

# ─── Retest dot ───
plot RetestDot = if firstRetest then close else Double.NaN;
RetestDot.SetPaintingStrategy(PaintingStrategy.POINTS);
RetestDot.SetLineWeight(4);
RetestDot.AssignValueColor(if boxDir == 1 then GlobalColor("Buy") else GlobalColor("Sell"));
RetestDot.HideBubble();

# ─── Alerts ───
Alert(triggerBuy,                       "Inside Candle BUY Triggered",  Alert.BAR, Sound.Ding);
Alert(triggerSell,                      "Inside Candle SELL Triggered", Alert.BAR, Sound.Ding);
Alert(firstRetest and boxDir == 1,      "BUY area RETEST",              Alert.BAR, Sound.Ring);
Alert(firstRetest and boxDir == -1,     "SELL area RETEST",             Alert.BAR, Sound.Ring);
