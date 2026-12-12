



# ST_MoxieIndicator
# Unified Revision 02/09/23 By Eric Purdy
# (c)Copyright 2018-23 Moxie Trader, LLC
# This code is copyrighted and protected under US copyright law. Any duplication or unauthorized use, distribution, or sale will be prosecuted. Any purchase of this code not from the original source of Moxie Trader or Simpler Trading was illegal and could contain malicious code.


declare lower;
DefineGlobalColor("UpTrend", Color.DARK_GREEN);
DefineGlobalColor("DownTrend", Color.RED);

def cTF = getAggregationPeriod();

input fifteenMinMoxie = {default "High", "Low"};
input proximityPercent = 10.0;

def mTF;
def sTF;

if cTF >= AggregationPeriod.WEEK {
mTF = AggregationPeriod.MONTH;
sTF = AggregationPeriod.MONTH;
} else if cTF >= AggregationPeriod.DAY {
mTF = AggregationPeriod.Week;
sTF = AggregationPeriod.Week;
} else if cTF >= AggregationPeriod.HOUR {
mTF = AggregationPeriod.DAY;
sTF = AggregationPeriod.DAY;
} else if cTF >= AggregationPeriod.FIFTEEN_MIN {
mTF = if fifteenMinMoxie == fifteenMinMoxie.High  then AggregationPeriod.TWO_HOURS else AggregationPeriod.HOUR;
sTF = if fifteenMinMoxie == fifteenMinMoxie.High then AggregationPeriod.HOUR else AggregationPeriod.THIRTY_MIN;
} else if cTF >=  AggregationPeriod.FIVE_MIN {
mTF = AggregationPeriod.FIFTEEN_MIN;
sTF = AggregationPeriod.FIFTEEN_MIN;
} else if cTF >=  AggregationPeriod.MIN {
mTF = AggregationPeriod.FIVE_MIN;
sTF = AggregationPeriod.FIVE_MIN;
} else {
mTF = AggregationPeriod.DAY;
sTF = AggregationPeriod.DAY;
}

def s5v = 12;def s5r = 26;def s5g = 9;def vc1 = ExpAverage(close(period = mTF) , s5v) - ExpAverage(close(period = mTF) , s5r);def va1 = ExpAverage(vc1, s5g);
plot Moxie = (vc1 - va1) * 3;
Moxie.SetStyle(Curve.FIRM);
Moxie.SetLineWeight(2);
Moxie.HideTitle();

def state = { default init, long, short};

switch (state[1]) {
    case init: 
        if (Moxie < Moxie[1]) then { 
            state = state.short; 
        } 
        else { 
            state = state.long; 
        } 
    case long: 
        if (Moxie < Moxie[1]) then { 
            state = state.short; 
        } 
        else { 
            state = state.long; 
        } 
    case short: 
        if (Moxie < Moxie[1]) then { 
            state = state.short; 
        } 
        else { 
            state = state.long; 
        } 
} 

Moxie.AssignValueColor(if state == state.short then GlobalColor("DownTrend") else GlobalColor("UpTrend"));

def s5v2 = 12;def s5r2 = 26;def s5g2 = 9;def vc12 = ExpAverage(close(period = sTF) , s5v2) - ExpAverage(close(period = sTF) , s5r2);def va12 = ExpAverage(vc12, s5g2);
plot Moxie15Alt = if cTF == AggregationPeriod.FIFTEEN_MIN then (vc12 - va12) * 3 else double.nan;
Moxie15Alt.SetStyle(Curve.FIRM);
Moxie15Alt.SetLineWeight(2);
Moxie15Alt.HideTitle();

def state2 = { default init, long, short};

switch (state2[1]) {
    case init: 
        if (Moxie15Alt < Moxie15Alt[1]) then { 
            state2 = state2.short; 
        } 
        else { 
            state2 = state2.long; 
        } 
    case long: 
        if (Moxie15Alt < Moxie15Alt[1]) then { 
            state2 = state2.short; 
        } 
        else { 
            state2 = state2.long; 
        } 
    case short: 
        if (Moxie15Alt < Moxie15Alt[1]) then { 
            state2 = state2.short; 
        } 
        else { 
            state2 = state2.long; 
        } 
} 

Moxie15Alt.AssignValueColor(if state2 == state2.short then GlobalColor("DownTrend") else GlobalColor("UpTrend"));

plot zeroLine = if close[-1] > 0 then 0 else Double.NaN;
zeroLine.SetDefaultColor(Color.GRAY);
zeroLine.SetStyle(Curve.FIRM);
zeroLine.SetLineWeight(2);
zeroLine.HideBubble();
zeroLine.HideTitle();

plot PowerDots = if cTF == aggregationPeriod.FIFTEEN_MIN and 100*AbsValue(Moxie-Moxie15Alt)/highest(moxie, 100) < proximityPercent then 0 else double.nan;
PowerDots.setPaintingStrategy(paintingStrategy.POINTS);
PowerDots.setDefaultColor(color.yellow);
PowerDots.setLineWeight(2);




