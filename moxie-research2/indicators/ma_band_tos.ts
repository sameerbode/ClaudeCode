# MA Band @SamB — ThinkOrSwim ThinkScript
# Converted from TradingView Pine Script v6
# Features: 5 MAs, band fill, ATR trailing stop, inside candle detection, candle coloring

# ──────────────────────────────────────────────
# MA Inputs
# ──────────────────────────────────────────────
input ma1Type = {default "EMA", "SMA", "WMA", "HMA", "DEMA", "TEMA"};
input ma1Len  = 9;
input ma2Type = {default "EMA", "SMA", "WMA", "HMA", "DEMA", "TEMA"};
input ma2Len  = 21;
input ma3Type = {default "EMA", "SMA", "WMA", "HMA", "DEMA", "TEMA"};
input ma3Len  = 50;
input ma4Type = {"EMA", default "SMA", "WMA", "HMA", "DEMA", "TEMA"};
input ma4Len  = 100;
input ma5Type = {"EMA", default "SMA", "WMA", "HMA", "DEMA", "TEMA"};
input ma5Len  = 200;

# ──────────────────────────────────────────────
# ATR Trailing Stop Inputs
# ──────────────────────────────────────────────
input enableATR   = yes;
input atrLength   = 14;
input atrFactor   = 2.0;

# ──────────────────────────────────────────────
# Inside Candle Inputs
# ──────────────────────────────────────────────
input enableInside = yes;
input insideMode   = {default "CloseInsideBody", "BodyInsideBody", "WickInsideWick"};
input showInsideBg = yes;

# ──────────────────────────────────────────────
# Candle Color / Signal Inputs
# ──────────────────────────────────────────────
input enableCandleColor = yes;
input enableSignals     = yes;

# ──────────────────────────────────────────────
# MA Calculations
# ──────────────────────────────────────────────

# --- MA 1 ---
def ma1e1 = ExpAverage(close, ma1Len);
def ma1e2 = ExpAverage(ma1e1, ma1Len);
def ma1e3 = ExpAverage(ma1e2, ma1Len);
def ma1val = if ma1Type == ma1Type."SMA" then SimpleMovingAvg(close, ma1Len)
    else if ma1Type == ma1Type."EMA" then ma1e1
    else if ma1Type == ma1Type."WMA" then WMA(close, ma1Len)
    else if ma1Type == ma1Type."HMA" then HullMovingAvg(close, ma1Len)
    else if ma1Type == ma1Type."DEMA" then 2 * ma1e1 - ma1e2
    else if ma1Type == ma1Type."TEMA" then 3 * (ma1e1 - ma1e2) + ma1e3
    else SimpleMovingAvg(close, ma1Len);

# --- MA 2 ---
def ma2e1 = ExpAverage(close, ma2Len);
def ma2e2 = ExpAverage(ma2e1, ma2Len);
def ma2e3 = ExpAverage(ma2e2, ma2Len);
def ma2val = if ma2Type == ma2Type."SMA" then SimpleMovingAvg(close, ma2Len)
    else if ma2Type == ma2Type."EMA" then ma2e1
    else if ma2Type == ma2Type."WMA" then WMA(close, ma2Len)
    else if ma2Type == ma2Type."HMA" then HullMovingAvg(close, ma2Len)
    else if ma2Type == ma2Type."DEMA" then 2 * ma2e1 - ma2e2
    else if ma2Type == ma2Type."TEMA" then 3 * (ma2e1 - ma2e2) + ma2e3
    else SimpleMovingAvg(close, ma2Len);

# --- MA 3 ---
def ma3e1 = ExpAverage(close, ma3Len);
def ma3e2 = ExpAverage(ma3e1, ma3Len);
def ma3e3 = ExpAverage(ma3e2, ma3Len);
def ma3val = if ma3Type == ma3Type."SMA" then SimpleMovingAvg(close, ma3Len)
    else if ma3Type == ma3Type."EMA" then ma3e1
    else if ma3Type == ma3Type."WMA" then WMA(close, ma3Len)
    else if ma3Type == ma3Type."HMA" then HullMovingAvg(close, ma3Len)
    else if ma3Type == ma3Type."DEMA" then 2 * ma3e1 - ma3e2
    else if ma3Type == ma3Type."TEMA" then 3 * (ma3e1 - ma3e2) + ma3e3
    else SimpleMovingAvg(close, ma3Len);

# --- MA 4 ---
def ma4e1 = ExpAverage(close, ma4Len);
def ma4e2 = ExpAverage(ma4e1, ma4Len);
def ma4e3 = ExpAverage(ma4e2, ma4Len);
def ma4val = if ma4Type == ma4Type."SMA" then SimpleMovingAvg(close, ma4Len)
    else if ma4Type == ma4Type."EMA" then ma4e1
    else if ma4Type == ma4Type."WMA" then WMA(close, ma4Len)
    else if ma4Type == ma4Type."HMA" then HullMovingAvg(close, ma4Len)
    else if ma4Type == ma4Type."DEMA" then 2 * ma4e1 - ma4e2
    else if ma4Type == ma4Type."TEMA" then 3 * (ma4e1 - ma4e2) + ma4e3
    else SimpleMovingAvg(close, ma4Len);

# --- MA 5 ---
def ma5e1 = ExpAverage(close, ma5Len);
def ma5e2 = ExpAverage(ma5e1, ma5Len);
def ma5e3 = ExpAverage(ma5e2, ma5Len);
def ma5val = if ma5Type == ma5Type."SMA" then SimpleMovingAvg(close, ma5Len)
    else if ma5Type == ma5Type."EMA" then ma5e1
    else if ma5Type == ma5Type."WMA" then WMA(close, ma5Len)
    else if ma5Type == ma5Type."HMA" then HullMovingAvg(close, ma5Len)
    else if ma5Type == ma5Type."DEMA" then 2 * ma5e1 - ma5e2
    else if ma5Type == ma5Type."TEMA" then 3 * (ma5e1 - ma5e2) + ma5e3
    else SimpleMovingAvg(close, ma5Len);

# ──────────────────────────────────────────────
# Plot MAs
# ──────────────────────────────────────────────
plot pMA1 = ma1val;
pMA1.SetDefaultColor(Color.YELLOW);
pMA1.SetLineWeight(2);

plot pMA2 = ma2val;
pMA2.SetDefaultColor(Color.CYAN);
pMA2.SetLineWeight(2);

plot pMA3 = ma3val;
pMA3.SetDefaultColor(Color.WHITE);
pMA3.SetLineWeight(2);

plot pMA4 = ma4val;
pMA4.SetDefaultColor(Color.ORANGE);
pMA4.SetLineWeight(1);

plot pMA5 = ma5val;
pMA5.SetDefaultColor(Color.RED);
pMA5.SetLineWeight(1);

# ──────────────────────────────────────────────
# Band Fill (between MA1 and MA3)
# ──────────────────────────────────────────────
AddCloud(ma1val, ma3val, Color.DARK_GREEN, Color.DARK_RED);

# ──────────────────────────────────────────────
# Band Change Signals (MA1 crosses MA3)
# ──────────────────────────────────────────────
def bullCross = ma1val crosses above ma3val;
def bearCross = ma1val crosses below ma3val;

plot BullSignal = if enableSignals and bullCross then low else Double.NaN;
BullSignal.SetPaintingStrategy(PaintingStrategy.ARROW_UP);
BullSignal.SetDefaultColor(Color.GREEN);
BullSignal.SetLineWeight(2);

plot BearSignal = if enableSignals and bearCross then high else Double.NaN;
BearSignal.SetPaintingStrategy(PaintingStrategy.ARROW_DOWN);
BearSignal.SetDefaultColor(Color.RED);
BearSignal.SetLineWeight(2);

# ──────────────────────────────────────────────
# ATR Trailing Stop
# ──────────────────────────────────────────────
def atrVal = ATR(atrLength);
def rawLong  = close - atrFactor * atrVal;
def rawShort = close + atrFactor * atrVal;

# rec declarations — atrStopVal must come first so atrDirVal can reference it
rec atrStopVal;
rec atrDirVal;

atrDirVal = if IsNaN(atrDirVal[1]) then 1
    else if atrDirVal[1] == 1 and close < atrStopVal[1] then -1
    else if atrDirVal[1] == -1 and close > atrStopVal[1] then 1
    else atrDirVal[1];

atrStopVal = if IsNaN(atrStopVal[1]) then close
    else if atrDirVal == 1 and atrDirVal[1] == 1 then Max(rawLong, atrStopVal[1])
    else if atrDirVal == 1 then rawLong
    else if atrDirVal == -1 and atrDirVal[1] == -1 then Min(rawShort, atrStopVal[1])
    else rawShort;

plot pATRStop = if enableATR then atrStopVal else Double.NaN;
pATRStop.SetPaintingStrategy(PaintingStrategy.POINTS);
pATRStop.SetLineWeight(3);
pATRStop.AssignValueColor(if atrDirVal == 1 then Color.GREEN else Color.RED);

# ATR Fill
def atrFillPrice = if enableATR then close else Double.NaN;
def atrFillStop  = if enableATR then atrStopVal else Double.NaN;
AddCloud(atrFillPrice, atrFillStop, Color.DARK_GREEN, Color.DARK_RED);

# ──────────────────────────────────────────────
# Inside Candle Detection
# ──────────────────────────────────────────────
def prevBodyTop = Max(open[1], close[1]);
def prevBodyBot = Min(open[1], close[1]);
def curBodyTop  = Max(open, close);
def curBodyBot  = Min(open, close);

def isInside = enableInside and (
    if insideMode == insideMode."BodyInsideBody"
        then curBodyTop <= prevBodyTop and curBodyBot >= prevBodyBot
    else if insideMode == insideMode."WickInsideWick"
        then high <= high[1] and low >= low[1]
    else close <= prevBodyTop and close >= prevBodyBot
);

# Inside candle background
AssignBackgroundColor(if showInsideBg and isInside
    then Color.DARK_ORANGE else Color.CURRENT);

# ──────────────────────────────────────────────
# Candle Coloring
# Bull trend: MA1 >= MA2 >= MA3 -> green shades
# Bear trend -> red shades
# Inside candle -> yellow override
# ──────────────────────────────────────────────
def isBull     = ma1val >= ma2val and ma2val >= ma3val;
def isUpCandle = close >= open;

AssignPriceColor(
    if !enableCandleColor then Color.CURRENT
    else if isInside then Color.YELLOW
    else if isBull and isUpCandle then Color.GREEN
    else if isBull and !isUpCandle then Color.DARK_GREEN
    else if !isBull and isUpCandle then Color.RED
    else Color.DARK_RED
);

# ──────────────────────────────────────────────
# Inside Candle Alert
# ──────────────────────────────────────────────
Alert(isInside, "Inside Candle Formed", Alert.BAR, Sound.Ding);
