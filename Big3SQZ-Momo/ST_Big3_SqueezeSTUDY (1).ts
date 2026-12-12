



# ST_Big3_Squeeze 
# (c) 2024-26 SIMPLER TRADING, LLC
# *** SHARING AND/OR MODIFICATION OF THIS SOURCE CODE IS EXPRESSLY PROHIBITED BY THE TERMS OF YOUR USER AGREEMENT ***
# Revision: 3/12/26 - Taylor Horton

declare lower;
input size = FontSize.Small ;
input location = Location.Bottom_left;

def nBB1 = 2.0;
def Length1 = 20.0;
def nK_Mid1 = 1.75;
def BIG3SQUEEZE = reference BollingerBands("num_dev_up" = nBB1, "length" = Length1 )."upperband" - KeltnerChannels("factor" = nK_Mid1, "length" = Length1)."Upper_Band";
def sqz = BIG3SQUEEZE < 0;
def fastLength = 24;
def slowLength = 52;
def MACDLength = 9;
def averageType = AverageType.EXPONENTIAL;
def showBreakoutSignals = yes;
def Value = MovingAverage(averageType, close, fastLength) - MovingAverage(averageType, close, slowLength);
def Avg = MovingAverage(averageType, Value, MACDLength);
plot Diff = Value - Avg;
def ATRBULL = close > ATRTrailingStop("atr period" = 9, "atr factor" = 2.4, "average type" = "EXPONENTIAL");
def ATRBEAR = close < ATRTrailingStop("atr period" = 9, "atr factor" = 2.4, "average type" = "EXPONENTIAL");
def SMA200 = SimpleMovingAvg(close, 200);
def SMA50 = SimpleMovingAvg(close, 50);
def EMA55 = ExpAverage(close, 55);
def EMA34 = ExpAverage(close, 34);
def EMA21 = ExpAverage(close, 21);
def EMA8 = ExpAverage(close, 8);
def EMA5 = ExpAverage(close, 5);
def SN = EMA5 < EMA8 and EMA8 < EMA21 and EMA21 < EMA34 and EMA21 < SMA50;
def B3BEAR = SN and close < SMA50;
def isSlopingLower = SMA50 < SMA50[1];
def isSlopingHigher = SMA50 > SMA50[1];
def isSlopingLower2 = EMA21 < EMA21[1];
def isSlopingHigher2 = EMA21 > EMA21[1];
def isSlopingLower3 = SMA200 < SMA200[1];
def isSlopingHigher3 = SMA200 > SMA200[1];
def isslopinghigher4 = EMA8 > EMA8[1];
def SP = EMA5 > EMA8 and EMA8 > EMA21 and EMA21 > EMA34 and EMA21 > SMA50 and EMA8 > SMA200 and close > SMA200 and isSlopingHigher;
def Bull1 =  Diff > 0 and Diff > Diff[1]; 
def Bull2 = isSlopingHigher;
def Bull3 = isSlopingHigher2;
def Bull4 = isSlopingHigher3;
def Bull5 = SP;
def Bull6 = close > EMA21;
def Bull7 = close > SMA50;
def Bull8 = close > SMA200;
def Bull9 = EMA8 > EMA21;
def Bull10 = EMA8 > SMA50;
def Bull11 = EMA8 > SMA200;
def Bull12 = EMA21 > SMA50;
def Bull13 = EMA21 > SMA200;
def Bull14 = SMA50 > SMA200;
def Bull15 = ATRBULL;
def BullScore = Bull1 + Bull2 + Bull3 + Bull4 + Bull5 + Bull6 + Bull7 + Bull8 + Bull9 + Bull10 + Bull11 + Bull12 + Bull13 + Bull14 + Bull15;
def Bear1 = Diff <0 and Diff < Diff[1];
def Bear2 = isSlopingLower;
def Bear3 = isSlopingLower2;
def Bear4 = isSlopingLower3;
def Bear5 = SN;
def Bear6 = close < EMA21;
def Bear7 = close < SMA50;
def Bear8 = close < SMA200;
def Bear9 = EMA8 < EMA21;
def Bear10 = EMA8 < SMA50;
def Bear11 = EMA8 < SMA200;
def Bear12 = EMA21 < SMA50;
def Bear13 = EMA21 < SMA200;
def Bear14 = SMA50 < SMA200;
def Bear15 = ATRBEAR;
def BearScore = Bear1 + Bear2 + Bear3 + Bear4 + Bear5 + Bear6 + Bear7 + Bear8 + Bear9 + Bear10 + Bear11 + Bear12 + Bear13 + Bear14 + Bear15;
def B3Score = BullScore - BearScore;
def S1 = isSlopingHigher and isSlopingHigher2 and isSlopingHigher3 and EMA5 > EMA8 and EMA8 > EMA21 and EMA21 > EMA34 and close > EMA21 and close > SMA50 and close > SMA200 and EMA8 > EMA21 and EMA8 > SMA50 and EMA8 > SMA200 and EMA21 > SMA50 and EMA21 > SMA200 and SMA50 > SMA200 and ATRBULL;
def S2 = isSlopingLower and isSlopingLower2 and isSlopingLower3 and EMA5 < EMA8 and EMA8 < EMA21 and EMA21 < EMA34 and close < EMA21 and close < SMA50 and close < SMA200 and EMA8 < EMA21 and EMA8 < SMA50 and EMA8 < SMA200 and EMA21 < SMA50 and EMA21 < SMA200 and SMA50 < SMA200 and ATRBEAR;
def SLINGBULL = sqz and S1 and Diff < 0 and Diff > Diff[1];
def SLINGBEAR = sqz and S2 and Diff > 0 and Diff < Diff[1];

####
def atrLength1 = 14;
def emaLength1 = 21;
def atr = Average(TrueRange(high, close, low), atrLength1);
def ema = ExpAverage(close, emaLength1);
def price = close;
def atrsFromEMA = (price - ema) / atr;
def ScoreBull = B3Score > 14;
def ScoreBear = B3Score < -14;
def BullZone = ATRSFromEma <= 1.25;
def BearZone = ATRSFromEMA >= -1.25;
def BUYZONE = ScoreBull and sqz and BullZone;
def SELLZONE = ScoreBear and sqz and BearZone;

####

plot APlusBull = if B3Score > 14 and sqz then 0 else Double.NaN;

plot APlusBear = if B3Score < -14 and sqz then 0 else Double.NaN;
plot SlingshotBull = if SLINGBULL then 0 else Double.NaN;
plot SlingshotBear = if SLINGBEAR then 0 else Double.NaN;

def BullZone2 = ATRSFromEma <=1.5;
def BearZone2 = ATRSFromEMA >=-1.5;
def BUYZONE2 = ScoreBull and sqz and BullZone2;
def SELLZONE2 = ScoreBear and sqz and BearZone2;

#MUST HAVE -- GLOBAL Colors
DefineGlobalColor("BuyZone", Color.green);
DefineGlobalColor("BuyZone2", color.dark_green);
DefineGlobalColor("SellZone", Color.red);
DefineGlobalColor("SellZone2", color.dark_red);
DefineGlobalColor("SqueezeLabel", createcolor(0, 102, 255));
DefineGlobalColor("Neutral", color.dark_gray);

AddLabel(yes, " ENTRY ", if BUYZONE then GlobalColor("BuyZone") else if BUYZONE2 then GlobalColor("BuyZone2") else if SELLZONE then GlobalColor("SellZone") else if SELLZONE2 then GlobalColor("SellZone2") else if sqz then GlobalColor("SqueezeLabel") else GlobalColor("Neutral"),  location, size); 

APlusBull.SetHiding(!showBreakoutSignals);
SlingshotBull.SetHiding(!showBreakoutSignals);
APlusBear.SetHiding(!showBreakoutSignals);
SlingshotBear.SetHiding(!showBreakoutSignals);
APlusBull.SetLineWeight(5);
SlingshotBull.SetLineWeight(5);
APlusBear.SetLineWeight(5);

SlingshotBear.SetLineWeight(5);
Diff.SetLineWeight(5);
Diff.setPaintingStrategy(paintingStrategy.LINE);
Diff.DefineColor("Positive and Up",createcolor(0, 102, 255));
Diff.DefineColor("Positive and Down", createcolor(0, 102, 255));
Diff.DefineColor("Negative and Down", createcolor(0, 0, 255));
Diff.DefineColor("Negative and Up", createcolor(0, 0, 255));
Diff.AssignValueColor(if Diff >= 0 then if Diff > Diff[1] then Diff.Color("Positive and Up") else Diff.Color("Positive and Down") else if Diff < Diff[1] then Diff.Color("Negative and Down") else Diff.Color("Negative and Up"));

APlusBull.SetDefaultColor(Color.green);
APlusBull.SetPaintingStrategy(PaintingStrategy.ARROW_UP);
                                                          
SlingshotBull.SetDefaultColor(Color.CYAN);
SlingshotBull.SetPaintingStrategy(PaintingStrategy.ARROW_UP);
APlusBear.SetDefaultColor(Color.red);
APlusBear.SetPaintingStrategy(PaintingStrategy.ARROW_DOWN);
SlingshotBear.SetDefaultColor(Color.DARK_ORANGE);
SlingshotBear.SetPaintingStrategy(PaintingStrategy.ARROW_DOWN);
plot Squeeze = If(IsNaN(close), Double.NaN, 0);
Squeeze.DefineColor("NoSqueeze", Color.GREEN);
Squeeze.DefineColor("Big 3 Squeeze", CreateColor(0, 102, 255));
Squeeze.AssignValueColor(if sqz then Squeeze.Color("Big 3 Squeeze") else Squeeze.Color("noSqueeze"));
Squeeze.SetPaintingStrategy(PaintingStrategy.POINTS);
Squeeze.SetLineWeight(5);

