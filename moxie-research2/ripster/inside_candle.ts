# Inside Candle — ThinkorSwim Study
# Converted from TradingView Pine v5

declare upper;

input markStyle = {default "Both", "Bar Color", "Background", "Dot Below"};
#hint markStyle: How to display inside candles

input insideMode = {default "Close Inside Body", "Body Inside Body", "Wick Inside Wick"};
#hint insideMode: Close Inside Body = candle closed within prior body. Body Inside Body = entire body within prior body. Wick Inside Wick = entire range within prior range.

DefineGlobalColor("Inside", Color.YELLOW);

# ─── Previous candle body ───
def prevBodyTop = Max(open[1], close[1]);
def prevBodyBot = Min(open[1], close[1]);
def curBodyTop  = Max(open, close);
def curBodyBot  = Min(open, close);

# ─── Detection ───
def isInside;
switch (insideMode) {
case "Close Inside Body":
    isInside = if close <= prevBodyTop and close >= prevBodyBot then 1 else 0;
case "Body Inside Body":
    isInside = if curBodyTop <= prevBodyTop and curBodyBot >= prevBodyBot then 1 else 0;
case "Wick Inside Wick":
    isInside = if high <= high[1] and low >= low[1] then 1 else 0;
}

def showBar = markStyle == markStyle."Bar Color" or markStyle == markStyle."Both";
def showBg  = markStyle == markStyle."Background" or markStyle == markStyle."Both";
def showDot = markStyle == markStyle."Dot Below" or markStyle == markStyle."Both";

# ─── Bar Color ───
AssignPriceColor(if showBar and isInside then GlobalColor("Inside") else Color.CURRENT);

# ─── Background highlight ───
AddCloud(if showBg and isInside then high else Double.NaN,
         if showBg and isInside then low  else Double.NaN,
         GlobalColor("Inside"), GlobalColor("Inside"));

# ─── Dot below bar ───
plot DotBelow = if showDot and isInside then low - (TickSize() * 5) else Double.NaN;
DotBelow.SetPaintingStrategy(PaintingStrategy.POINTS);
DotBelow.SetLineWeight(3);
DotBelow.AssignValueColor(GlobalColor("Inside"));
DotBelow.HideBubble();
DotBelow.HideTitle();

# ─── Alert ───
Alert(isInside and !isInside[1], "Inside candle formed", Alert.BAR, Sound.Ding);
