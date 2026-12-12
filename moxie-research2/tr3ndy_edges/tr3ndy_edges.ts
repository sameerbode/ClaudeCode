# Tr3ndy Edges - ThinkScript
# Copyright trendytrading.co, for information visit https://www.trendytrading.co/utilities/terms-conditions
# @beezy

input ShowEdges = yes;
#hint ShowEdges: Choose to show the edges on the chart
input ShowDaily = yes;
#hint ShowEdges: Choose to show Daily edges.
input ShowTargets = yes;
#hint ShowTargets: Choose to show targets on daily.
input Accel_Decel = {default "NONE", "LINES", "ARROWS"};
#hint Arrows: Choose the line type for bullish/bearish edges
input Cloud = no;
#hint Cloud:  Choose whether to show the edge clouds
input Banner = yes ;
#hint Banner: Show banner on chart
input show_only_last_period = yes;
#hint Show_only_last_period: Choose whether to only show the current edges

# Define Colors
plot color = Double.NaN;
color.DefineColor("DayEdge", Color.DARK_ORANGE);
color.DefineColor("DayMid", Color.DARK_ORANGE);
color.DefineColor("WeekEdge", Color.YELLOW);
color.DefineColor("WeekMid", Color.YELLOW);
color.DefineColor("MonthEdge", Color.PLUM);
color.DefineColor("MonthMid", Color.PLUM);
color.DefineColor("YearEdge", Color.BLUE);
color.DefineColor("YearMid", Color.BLUE);
color.DefineColor("Targets", Color.WHITE);

# Other global defs
def today = if (GetDay() == GetLastDay()) or (GetLastDay() - 1 == GetDay()) then yes else no;

## Yearly
def yh = high(period = AggregationPeriod.YEAR)[1];
def yl = low(period = AggregationPeriod.YEAR)[1];

def yle = (yh - ((yh - yl) * .887));
def yue = (yl + ((yh - yl) * .887));
def ym = if !IsNaN(close(period = AggregationPeriod.YEAR)[0]) then (yl + ((yh - yl) * .5)) else Double.NaN;
def ySBu = if !IsNaN(close(period = AggregationPeriod.YEAR)[0]) then (yh - ((yh - yl) * .236)) else Double.NaN;
def yBu = if !IsNaN(close(period = AggregationPeriod.YEAR)[0]) then (yh - ((yh - yl) * .382)) else Double.NaN;
def yBe = if !IsNaN(close(period = AggregationPeriod.YEAR)[0]) then (yl + ((yh - yl) * .382)) else Double.NaN;
def ySBe = if !IsNaN(close(period = AggregationPeriod.YEAR)[0]) then (yl + ((yh - yl) * .236)) else Double.NaN;


plot YearlyLowerEdge = if ShowEdges and (if show_only_last_period then IsNaN(yle[-1]) or IsNaN(yle[-2]) else 1) then yle else Double.NaN;
plot YearlyUpperEdge = if ShowEdges and (if show_only_last_period then IsNaN(yue[-1]) or IsNaN(yue[-2]) else 1) then yue else Double.NaN;
plot YearlyMidEdge = if ShowEdges and IsNaN(ym[-1]) then ym else Double.NaN;

YearlyLowerEdge.SetPaintingStrategy(PaintingStrategy.HORIZONTAL);
YearlyLowerEdge.AssignValueColor(color.Color("YearEdge"));
YearlyUpperEdge.SetPaintingStrategy(PaintingStrategy.HORIZONTAL);
YearlyUpperEdge.AssignValueColor(color.Color("YearEdge"));
YearlyMidEdge.SetPaintingStrategy(PaintingStrategy.DASHES);
YearlyMidEdge.AssignValueColor(color.Color("YearMid"));

def bullishbearisharrows;
switch (Accel_Decel) {
case "NONE":
    bullishbearisharrows = 0;
case "LINES":
    bullishbearisharrows = 1;
case "ARROWS":
    bullishbearisharrows = 2;
}

YearlyUpperEdge.HideBubble();
YearlyLowerEdge.HideBubble();
YearlyMidEdge.HideBubble();

def year_period = GetAggregationPeriod() == AggregationPeriod.YEAR;

def yhiding1 = year_period;

def yhiding2 = !bullishbearisharrows or year_period;

YearlyLowerEdge.SetHiding(yhiding1);
YearlyUpperEdge.SetHiding(yhiding1);
YearlyMidEdge.SetHiding(yhiding1);

def ya = close >= yue;
def yb = close >= ySBu and close < yue;
def yc = close < ySBu and close >= yBu;
def yd = close < yBu and close > yBe;
def ye = close <= yBe and close > ySBe;
def yf = close <= ySBe and close > yle;
def yg = close <= yle;

AddLabel((ya or yb or yc or yd or ye or yf or yg) and Banner, Concat(("YEARLY "), if ya then "EXTREME BULLISH TR3ND" else if yb then "SUPER BULLISH TR3ND" else if yc then "BULLISH TR3ND" else if ye then "BEARISH TR3ND" else if yf then "SUPER BEARISH TR3ND" else if yg then "EXTREME BEARISH TR3ND" else if yd then "NEUTRAL TR3ND" else ""), if ya or yb or yc then Color.GREEN else if ye or yf or yg then Color.RED else Color.ORANGE);

AddCloud(if Cloud and !IsNaN(yue[-1]) and IsNaN(yue[-2]) then YearlyUpperEdge else Double.NaN, yh, Color.CYAN, color.Color("YearEdge"), no);
AddCloud(if Cloud  and !IsNaN(yle[-1]) and IsNaN(yle[-2]) then YearlyLowerEdge else Double.NaN, yl, color.Color("YearEdge"), Color.RED, no);

##Monthly

def check_month = GetAggregationPeriod() <= AggregationPeriod.MONTH;
def set_month = if !check_month then GetAggregationPeriod() else AggregationPeriod.MONTH;

def mh = if check_month then high(period = set_month)[1] else Double.NaN;
def ml = if check_month then low(period = set_month)[1] else Double.NaN;

def mle = (mh - ((mh - ml) * .887));
def mue = (ml + ((mh - ml) * .887));
def mm = if !IsNaN(close(period = set_month)[0]) then (ml + ((mh - ml) * .5)) else Double.NaN;
def mSBu = if !IsNaN(close(period = set_month)[0]) then (mh - ((mh - ml) * .236)) else Double.NaN;
def mBu = if !IsNaN(close(period = set_month)[0]) then (mh - ((mh - ml) * .382)) else Double.NaN;
def mBe = if !IsNaN(close(period = set_month)[0]) then (ml + ((mh - ml) * .382)) else Double.NaN;
def mSBe = if !IsNaN(close(period = set_month)[0]) then (ml + ((mh - ml) * .236)) else Double.NaN;


plot MonthlyLowerEdge = if ShowEdges and (if show_only_last_period then IsNaN(mle[-1]) or IsNaN(mle[-2]) else 1) then mle else Double.NaN;
plot MonthlyUpperEdge = if ShowEdges and (if show_only_last_period then IsNaN(mue[-1]) or IsNaN(mue[-2]) else 1) then mue else Double.NaN;
plot MonthlyMidEdge = if ShowEdges and IsNaN(mm[-1]) then mm else Double.NaN;

plot Accelerator = if today and ShowEdges then mBu else Double.NaN;
plot Decelerator = if today and ShowEdges then mBe else Double.NaN;

MonthlyLowerEdge.SetPaintingStrategy(PaintingStrategy.HORIZONTAL);
MonthlyLowerEdge.AssignValueColor(color.Color("MonthEdge"));
MonthlyUpperEdge.SetPaintingStrategy(PaintingStrategy.HORIZONTAL);
MonthlyUpperEdge.AssignValueColor(color.Color("MonthEdge"));
MonthlyMidEdge.SetPaintingStrategy(PaintingStrategy.DASHES);
MonthlyMidEdge.AssignValueColor(color.Color("MonthMid"));

Accelerator.SetPaintingStrategy(if bullishbearisharrows == 2 then PaintingStrategy.ARROW_UP else PaintingStrategy.LINE);
Accelerator.SetStyle(Curve.POINTS);
Accelerator.AssignValueColor(Color.GREEN);
Decelerator.SetPaintingStrategy(if bullishbearisharrows == 2 then PaintingStrategy.ARROW_DOWN else PaintingStrategy.LINE);
Decelerator.SetStyle(Curve.POINTS);
Decelerator.AssignValueColor(Color.LIGHT_RED);

MonthlyUpperEdge.HideBubble();
MonthlyLowerEdge.HideBubble();
MonthlyMidEdge.HideBubble();
Accelerator.HideBubble();
Decelerator.HideBubble();

def month_period = GetAggregationPeriod() == AggregationPeriod.MONTH;

def mhiding1 = month_period;

def mhiding2 = !bullishbearisharrows or month_period;

MonthlyLowerEdge.SetHiding(mhiding1);
MonthlyUpperEdge.SetHiding(mhiding1);
MonthlyMidEdge.SetHiding(mhiding1);
Accelerator.SetHiding(mhiding2);
Decelerator.SetHiding(mhiding2);

def ma = close >= mue;
def mb = close >= mSBu and close < mue;
def mc = close < mSBu and close >= mBu;
def md = close < mBu and close > mBe;
def me = close <= mBe and close > mSBe;
def mf = close <= mSBe and close > mle;
def mg = close <= mle;

AddLabel((ma or mb or mc or md or me or mf or mg) and Banner, Concat(("MONTHLY "), if ma then "EXTREME BULLISH TR3ND" else if mb then "SUPER BULLISH TR3ND" else if mc then "BULLISH TR3ND" else if me then "BEARISH TR3ND" else if mf then "SUPER BEARISH TR3ND" else if mg then "EXTREME BEARISH TR3ND" else if md then "NEUTRAL TR3ND" else ""), if ma or mb or mc then Color.GREEN else if me or mf or mg then Color.RED else Color.ORANGE);

AddCloud(if Cloud and !IsNaN(mue[-1]) and IsNaN(mue[-2]) then MonthlyUpperEdge else Double.NaN, mh, Color.CYAN, color.Color("MonthEdge"), no);
AddCloud(if Cloud  and !IsNaN(mle[-1]) and IsNaN(mle[-2]) then MonthlyLowerEdge else Double.NaN, ml, color.Color("MonthEdge"), Color.RED, no);

##Weekly

def check_week = GetAggregationPeriod() <= AggregationPeriod.WEEK;
def set_week = if !check_week then GetAggregationPeriod() else AggregationPeriod.WEEK;

def wh = if check_week then high(period = set_week)[1] else Double.NaN;
def wl = if check_week then low(period = set_week)[1] else Double.NaN;

def wle = (wh - ((wh - wl) * .887));
def wue = (wl + ((wh - wl) * .887));
def wm = if !IsNaN(close(period = set_week)[0]) then (wl + ((wh - wl) * .5)) else Double.NaN;
def wSBu = if 1 then (wh - ((wh - wl) * .236)) else Double.NaN;
def wBu = if 1 then (wh - ((wh - wl) * .382)) else Double.NaN;
def wBe = if 1 then (wl + ((wh - wl) * .382)) else Double.NaN;
def wSBe = if 1 then (wl + ((wh - wl) * .236)) else Double.NaN;

plot WeeklyLowerEdge = if ShowEdges and (if show_only_last_period then IsNaN(wle[-1]) or IsNaN(wle[-2]) else 1) then wle else Double.NaN;
plot WeeklyUpperEdge = if ShowEdges and (if show_only_last_period then IsNaN(wue[-1]) or IsNaN(wue[-2]) else 1) then wue else Double.NaN;
plot WeeklyMidEdge = if ShowEdges and IsNaN(wm[-1]) then wm else Double.NaN;

WeeklyLowerEdge.SetPaintingStrategy(PaintingStrategy.HORIZONTAL);
WeeklyLowerEdge.AssignValueColor(color.Color("WeekEdge"));
WeeklyUpperEdge.SetPaintingStrategy(PaintingStrategy.HORIZONTAL);
WeeklyUpperEdge.AssignValueColor(color.Color("WeekEdge"));
WeeklyMidEdge.SetPaintingStrategy(PaintingStrategy.DASHES);
WeeklyMidEdge.AssignValueColor(color.Color("WeekMid"));

WeeklyUpperEdge.HideBubble();
WeeklyLowerEdge.HideBubble();
WeeklyMidEdge.HideBubble();

def Week_period = GetAggregationPeriod() == AggregationPeriod.WEEK;

def whiding1 = Week_period;

def whiding2 = !bullishbearisharrows or Week_period;

WeeklyLowerEdge.SetHiding(whiding1);
WeeklyUpperEdge.SetHiding(whiding1);
WeeklyMidEdge.SetHiding(whiding1);

def wa = close >= wue;
def wb = close >= wSBu and close < wue;
def wc = close < wSBu and close >= wBu;
def wd = close < wBu and close > wBe;
def we = close <= wBe and close > wSBe;
def wf = close <= wSBe and close > wle;
def wg = close <= wle;

AddLabel((wa or wb or wc or wd or we or wf or wg) and Banner, Concat(("WEEKLY "), if wa then "EXTREME BULLISH TR3ND" else if wb then "SUPER BULLISH TR3ND" else if wc then "BULLISH TR3ND" else if we then "BEARISH TR3ND" else if wf then "SUPER BEARISH TR3ND" else if wg then "EXTREME BEARISH TR3ND" else if wd then "NEUTRAL TR3ND" else ""), if wa or wb or wc then Color.GREEN else if we or wf or wg then Color.RED else Color.ORANGE);

AddCloud(if Cloud and !IsNaN(wue[-1]) and IsNaN(wue[-2]) then WeeklyUpperEdge else Double.NaN, wh, Color.CYAN, color.Color("WeekEdge"), no);
AddCloud(if Cloud  and !IsNaN(wle[-1]) and IsNaN(wle[-2]) then WeeklyLowerEdge else Double.NaN, wl, color.Color("WeekEdge"), Color.RED, no);

## Daily Edges

def check_day = GetAggregationPeriod() <= AggregationPeriod.Day;
def set_day = if !check_day then GetAggregationPeriod() else AggregationPeriod.DAY;


def dh = if check_day then high(period = set_day)[1] else Double.NaN;
def dl =  if check_day then low(period = set_day)[1] else Double.NaN;
def DP =  if check_day then !IsNaN(close(period = set_day)[0]) else Double.NaN;


def dle = (dh - ((dh - dl) * .887));
def due = (dl + ((dh - dl) * .887));
def dm = if DP then (dl + ((dh - dl) * .5)) else Double.NaN;
def dSBu = if DP then (dh - ((dh - dl) * .236)) else Double.NaN;
def dBu = if DP then (dh - ((dh - dl) * .382)) else Double.NaN;
def dBe = if DP then (dl + ((dh - dl) * .382)) else Double.NaN;
def dSBe = if DP then (dl + ((dh - dl) * .236)) else Double.NaN;


plot DailyLowerEdge = if ShowEdges and ShowDaily and (if show_only_last_period then IsNaN(dle[-1]) or IsNaN(dle[-2]) else 1) then dle else Double.NaN;
plot DailyUpperEdge = if ShowEdges and ShowDaily and (if show_only_last_period then IsNaN(due[-1]) or IsNaN(due[-2]) else 1) then due else Double.NaN;
plot DailyMidEdge = if ShowEdges and ShowDaily and IsNaN(dm[-1]) then dm else Double.NaN;

DailyLowerEdge.SetPaintingStrategy(PaintingStrategy.HORIZONTAL);
DailyLowerEdge.AssignValueColor(color.Color("DayEdge"));
DailyUpperEdge.SetPaintingStrategy(PaintingStrategy.HORIZONTAL);
DailyUpperEdge.AssignValueColor(color.Color("DayEdge"));
DailyMidEdge.SetPaintingStrategy(PaintingStrategy.DASHES);
DailyMidEdge.AssignValueColor(color.Color("DayMid"));

DailyUpperEdge.HideBubble();
DailyLowerEdge.HideBubble();
DailyMidEdge.HideBubble();

def da = close >= due;
def db = close >= dSBu and close < due;
def dc = close < dSBu and close >= dBu;
def dd = close < dBu and close > dBe;
def de = close <= dBe and close > dSBe;
def df = close <= dSBe and close > dle;
def dg = close <= dle;

AddLabel((da or db or dc or dd or de or df or dg) and ShowDaily and Banner, Concat(("DAILY "), if da then "EXTREME BULLISH TR3ND" else if db then "SUPER BULLISH TR3ND" else if dc then "BULLISH TR3ND" else if de then "BEARISH TR3ND" else if df then "SUPER BEARISH TR3ND" else if dg then "EXTREME BEARISH TR3ND" else if dd then "NEUTRAL TR3ND" else ""), if da or db or dc then Color.GREEN else if de or df or dg then Color.RED else Color.ORANGE);

AddCloud(if Cloud and ShowDaily and !IsNaN(due[-1]) and IsNaN(due[-2]) then DailyUpperEdge else Double.NaN, dh, Color.CYAN, color.Color("DayEdge"), no);
AddCloud(if Cloud and ShowDaily and !IsNaN(dle[-1]) and IsNaN(dle[-2]) then DailyLowerEdge else Double.NaN, dl, color.Color("DayEdge"), Color.RED, no);

## DailyTargets

def check_four = GetAggregationPeriod() <= AggregationPeriod.FOUR_HOURS;
def set_four = if !check_four then GetAggregationPeriod() else AggregationPeriod.FOUR_HOURS;
def t1h =  if check_four then high(period = set_four)[1] else Double.NaN;
def t1l =  if check_four then low(period = set_four)[1] else Double.NaN;

def t2h =  if check_four then high(period = set_four)[1] else Double.NaN;
def t2l =  if check_four then low(period = set_four)[1] else Double.NaN;

def t1le = (t1h - ((t1h - t1l) * .887));
def t1ue = (t1l + ((t1h - t1l) * .887));
def t2le = (t2h - ((t2h - t2l) * .887));
def t2ue = (t2l + ((t2h - t2l) * .887));


plot Target1Upper = if ShowDaily and ShowTargets  and  (if show_only_last_period then IsNaN(t1ue[-1]) or IsNaN(t1ue[-2]) else 1) then t1ue else Double.NaN;
plot Target2Upper = if ShowDaily and ShowTargets  and  (if show_only_last_period then IsNaN(t2ue[-1]) and !IsNaN(t2ue) else 1) then t2ue else Double.NaN;
plot Target1Lower = if ShowDaily and ShowTargets  and (if show_only_last_period then IsNaN(t1le[-1]) and !IsNaN(t1le) else 1) then t1le else Double.NaN;
plot Target2Lower = if ShowDaily and ShowTargets  and (if show_only_last_period then IsNaN(t2le[-1]) and !IsNaN(t2le) else 1) then t2le else Double.NaN;

Target1Upper.SetPaintingStrategy(PaintingStrategy.DASHES);
Target1Upper.AssignValueColor(color.Color("Targets"));
Target2Upper.SetPaintingStrategy(PaintingStrategy.DASHES);
Target2Upper.AssignValueColor(color.Color("Targets"));
Target1Lower.SetPaintingStrategy(PaintingStrategy.DASHES);
Target1Lower.AssignValueColor(color.Color("Targets"));
Target2Lower.SetPaintingStrategy(PaintingStrategy.DASHES);
Target2Lower.AssignValueColor(color.Color("Targets"));
