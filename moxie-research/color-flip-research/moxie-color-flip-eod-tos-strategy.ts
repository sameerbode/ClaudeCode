# Moxie Color Flip + EOD — TOS Strategy
# Add as Strategy on 5-min SPY chart to backtest
#
# Long:  Moxie above zero + color flips GREEN
# Short: Moxie below zero + color flips RED
# Exit:  opposite color flip or 3:00 PM CST
# Cash session: 8:30 AM - 3:00 PM CST

input htfAgg = AggregationPeriod.FIFTEEN_MIN;
input sessionStartTime = 0830;
input sessionEndTime = 1500;

# Moxie on HTF
def htfClose = close(period = htfAgg);
def ema12 = ExpAverage(htfClose, 12);
def ema26 = ExpAverage(htfClose, 26);
def macdLine = ema12 - ema26;
def signalLine = ExpAverage(macdLine, 9);
def moxie = (macdLine - signalLine) * 3;

# Direction
def isRising = moxie > moxie[1];
def aboveZero = moxie > 0;

# Session
def inSession = SecondsFromTime(sessionStartTime) >= 0 and SecondsTillTime(sessionEndTime) > 0;

# Color flips
def flipToGreen = isRising and !isRising[1];
def flipToRed = !isRising and isRising[1];

# EOD
def eodExit = SecondsTillTime(sessionEndTime) <= 0 and SecondsTillTime(sessionEndTime) > -300;

# Entries
def longEntry = inSession and aboveZero and flipToGreen;
def shortEntry = inSession and !aboveZero and flipToRed;

# Long trades
AddOrder(OrderType.BUY_TO_OPEN, longEntry, open[-1], 1, Color.GREEN, Color.GREEN, "Long Entry");
AddOrder(OrderType.SELL_TO_CLOSE, flipToRed, open[-1], 1, Color.ORANGE, Color.ORANGE, "Long Exit Flip");
AddOrder(OrderType.SELL_TO_CLOSE, eodExit, close, 1, Color.GRAY, Color.GRAY, "Long Exit EOD");

# Short trades
AddOrder(OrderType.SELL_TO_OPEN, shortEntry, open[-1], 1, Color.RED, Color.RED, "Short Entry");
AddOrder(OrderType.BUY_TO_CLOSE, flipToGreen, open[-1], 1, Color.ORANGE, Color.ORANGE, "Short Exit Flip");
AddOrder(OrderType.BUY_TO_CLOSE, eodExit, close, 1, Color.GRAY, Color.GRAY, "Short Exit EOD");
