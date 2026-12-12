

# ST_MoxieIndicator_4Color
# 4-color candle variant of ST_MoxieIndicator
# Based on: Unified Revision 02/09/23 By Eric Purdy
# (c)Copyright 2018-23 Moxie Trader, LLC
# This code is copyrighted and protected under US copyright law. Any duplication or unauthorized use, distribution, or sale will be prosecuted. Any purchase of this code not from the original source of Moxie Trader or Simpler Trading was illegal and could contain malicious code.
#
# This version is an UPPER study that paints the price candles using FOUR colors driven by two
# conditions:
#     1) Moxie rising vs falling   (Moxie >= Moxie[1]  vs  Moxie < Moxie[1])
#     2) Moxie above vs below zero (Moxie >= 0          vs  Moxie < 0)
#
# The four resulting colors are user-editable in the study's settings (Globals tab):
#     RisingAbove   - Moxie rising  AND above 0  (strong bullish)
#     RisingBelow   - Moxie rising  AND below 0  (bullish momentum, still negative)
#     FallingAbove  - Moxie falling AND above 0  (weakening, still positive)
#     FallingBelow  - Moxie falling AND below 0  (strong bearish)

# User-customizable colors (editable under the study Globals tab)
DefineGlobalColor("RisingAbove", Color.GREEN);
DefineGlobalColor("RisingBelow", Color.LIGHT_GREEN);
DefineGlobalColor("FallingAbove", Color.LIGHT_RED);
DefineGlobalColor("FallingBelow", Color.RED);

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

# Condition 1: rising (long) vs falling (short) - same logic as original study
def rising = Moxie >= Moxie[1];

# Condition 2: above vs below the zero line
def above = Moxie >= 0;

AssignPriceColor(
    if rising and above then GlobalColor("RisingAbove")
    else if rising and !above then GlobalColor("RisingBelow")
    else if !rising and above then GlobalColor("FallingAbove")
    else GlobalColor("FallingBelow")
);
