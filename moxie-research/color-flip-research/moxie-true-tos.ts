# Moxie True — ThinkOrSwim Study
# Shows Moxie from HTF with GREEN/RED coloring
# Color Flip + EOD signals included
#
# Long:  Moxie above zero + color flips GREEN
# Short: Moxie below zero + color flips RED
# Exit:  opposite color flip or EOD (3:00 PM CST)
# Cash session: 8:30 AM - 3:00 PM CST

declare lower;

input htfAgg = AggregationPeriod.FIFTEEN_MIN;
input sessionStartTime = 0830;
input sessionEndTime = 1500;
input showSignals = yes;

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

# Plot Moxie
plot MoxieLine = moxie;
MoxieLine.SetLineWeight(3);
MoxieLine.AssignValueColor(if isRising then Color.DARK_GREEN else Color.RED);

plot Zero = 0;
Zero.SetDefaultColor(Color.GRAY);
Zero.SetLineWeight(2);

# Session filter
def inSession = SecondsFromTime(sessionStartTime) >= 0 and SecondsTillTime(sessionEndTime) > 0;

# Color flips
def flipToGreen = isRising and !isRising[1];
def flipToRed = !isRising and isRising[1];

# Entry signals
def longSignal = inSession and aboveZero and flipToGreen;
def shortSignal = inSession and !aboveZero and flipToRed;

# EOD exit window
def eodExit = SecondsTillTime(sessionEndTime) <= 0 and SecondsTillTime(sessionEndTime) > -300;

# Trade state: 0 = flat, 1 = long, -1 = short
rec state = if state[1] == 1 and (flipToRed or eodExit) then 0
            else if state[1] == -1 and (flipToGreen or eodExit) then 0
            else if longSignal and state[1] == 0 then 1
            else if shortSignal and state[1] == 0 then -1
            else state[1];

# Signal plots
def le = showSignals and state == 1 and state[1] != 1;
def se = showSignals and state == -1 and state[1] != -1;
def lx = showSignals and state[1] == 1 and state != 1;
def sx = showSignals and state[1] == -1 and state != -1;

plot LongEntry = if le then moxie else Double.NaN;
LongEntry.SetPaintingStrategy(PaintingStrategy.ARROW_UP);
LongEntry.SetDefaultColor(Color.GREEN);
LongEntry.SetLineWeight(3);

plot ShortEntry = if se then moxie else Double.NaN;
ShortEntry.SetPaintingStrategy(PaintingStrategy.ARROW_DOWN);
ShortEntry.SetDefaultColor(Color.RED);
ShortEntry.SetLineWeight(3);

plot ExitSignal = if lx or sx then moxie else Double.NaN;
ExitSignal.SetPaintingStrategy(PaintingStrategy.POINTS);
ExitSignal.SetDefaultColor(Color.ORANGE);
ExitSignal.SetLineWeight(3);

# Background
AssignBackgroundColor(if state == 1 then Color.DARK_GREEN
                      else if state == -1 then Color.DARK_RED
                      else Color.CURRENT);

# Labels
AddLabel(yes, "Moxie: " + Round(moxie, 2), if isRising then Color.GREEN else Color.RED);
AddLabel(yes, if aboveZero then "Above Zero" else "Below Zero", if aboveZero then Color.GREEN else Color.RED);
AddLabel(yes, if state == 1 then "LONG" else if state == -1 then "SHORT" else "FLAT",
    if state == 1 then Color.GREEN else if state == -1 then Color.RED else Color.GRAY);
AddLabel(yes, if inSession then "Session OPEN" else "Session CLOSED",
    if inSession then Color.GREEN else Color.RED);

# Alerts
Alert(le, "Moxie LONG Entry", Alert.BAR, Sound.Ding);
Alert(se, "Moxie SHORT Entry", Alert.BAR, Sound.Ring);
Alert(lx or sx, "Moxie Exit", Alert.BAR, Sound.Bell);
