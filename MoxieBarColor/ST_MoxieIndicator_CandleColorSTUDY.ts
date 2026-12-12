

# ST_MoxieIndicator_CandleColor
# Candle-color variant of ST_MoxieIndicator
# Based on: Unified Revision 02/09/23 By Eric Purdy
# (c)Copyright 2018-23 Moxie Trader, LLC
# This code is copyrighted and protected under US copyright law. Any duplication or unauthorized use, distribution, or sale will be prosecuted. Any purchase of this code not from the original source of Moxie Trader or Simpler Trading was illegal and could contain malicious code.
#
# This version is an UPPER study: it paints the price candles with the Moxie trend color
# (green = Moxie rising / long state, red = Moxie falling / short state) instead of plotting
# the Moxie line in a lower pane.

DefineGlobalColor("UpTrend", Color.DARK_GREEN);
DefineGlobalColor("DownTrend", Color.RED);

def cTF = getAggregationPeriod();

input fifteenMinMoxie = {default "High", "Low"};

def mTF;

if cTF >= AggregationPeriod.WEEK {
mTF = AggregationPeriod.MONTH;
} else if cTF >= AggregationPeriod.DAY {
mTF = AggregationPeriod.Week;
} else if cTF >= AggregationPeriod.HOUR {
mTF = AggregationPeriod.DAY;
} else if cTF >= AggregationPeriod.FIFTEEN_MIN {
mTF = if fifteenMinMoxie == fifteenMinMoxie.High then AggregationPeriod.TWO_HOURS else AggregationPeriod.HOUR;
} else if cTF >= AggregationPeriod.FIVE_MIN {
mTF = AggregationPeriod.FIFTEEN_MIN;
} else if cTF >= AggregationPeriod.MIN {
mTF = AggregationPeriod.FIVE_MIN;
} else {
mTF = AggregationPeriod.DAY;
}

def s5v = 12;
def s5r = 26;
def s5g = 9;
def vc1 = ExpAverage(close(period = mTF), s5v) - ExpAverage(close(period = mTF), s5r);
def va1 = ExpAverage(vc1, s5g);
def Moxie = (vc1 - va1) * 3;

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

AssignPriceColor(if state == state.short then GlobalColor("DownTrend") else GlobalColor("UpTrend"));
