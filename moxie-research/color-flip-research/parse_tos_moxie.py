"""Parse TOS strategy report to extract Moxie values per 5-min bar.
Then compare against Alpaca ground truth."""
import re
import pandas as pd

# Raw TOS data (cleaned from copy-paste artifacts)
raw = """1;testM(Moxie=-1.08);Sell to Close;-1.0;$661.99;3/19/26 8:35 AM;$5.02;$5.74;-1.0
2;testM(Moxie=-1.88);Buy to Open;1.0;$656.97;3/19/26 8:35 AM;;$5.02;0.0
3;testM(Moxie=-1.08);Sell to Open;-1.0;$661.99;3/19/26 8:35 AM;;$10.76;-1.0
4;testM(Moxie=-1.88);Buy to Close;1.0;$656.19;3/19/26 8:40 AM;$5.81;$10.83;0.0
5;testM(Moxie=-1.88);Buy to Open;1.0;$656.19;3/19/26 8:40 AM;;$11.98;1.0
6;testM(Moxie=-1.88);Sell to Close;-1.0;$656.19;3/19/26 8:45 AM;$0.00;$10.83;0.0
7;testM(Moxie=-1.88);Sell to Open;-1.0;$656.19;3/19/26 8:45 AM;;$9.08;-1.0
8;testM(Moxie=-2.00);Buy to Close;1.0;$657.33;3/19/26 8:50 AM;($1.15);$9.68;0.0
9;testM(Moxie=-2.00);Buy to Open;1.0;$657.33;3/19/26 8:50 AM;;$11.15;1.0
10;testM(Moxie=-2.00);Sell to Close;-1.0;$657.33;3/19/26 8:55 AM;$0.00;$9.68;0.0
11;testM(Moxie=-2.00);Sell to Open;-1.0;$657.33;3/19/26 8:55 AM;;$8.35;-1.0
12;testM(Moxie=-2.00);Buy to Close;1.0;$658.80;3/19/26 9:00 AM;($1.47);$8.21;0.0
13;testM(Moxie=-2.00);Buy to Open;1.0;$658.80;3/19/26 9:00 AM;;$7.74;1.0
14;testM(Moxie=-2.00);Sell to Close;-1.0;$658.80;3/19/26 9:05 AM;$0.00;$8.21;0.0
15;testM(Moxie=-2.00);Sell to Open;-1.0;$658.80;3/19/26 9:05 AM;;$8.75;-1.0
16;testM(Moxie=-2.03);Buy to Close;1.0;$658.35;3/19/26 9:10 AM;$0.45;$8.66;0.0
17;testM(Moxie=-2.03);Buy to Open;1.0;$658.35;3/19/26 9:10 AM;;$8.42;1.0
18;testM(Moxie=-2.03);Sell to Close;-1.0;$658.35;3/19/26 9:15 AM;$0.00;$8.66;0.0
19;testM(Moxie=-2.03);Sell to Open;-1.0;$658.35;3/19/26 9:15 AM;;$9.38;-1.0
20;testM(Moxie=-2.23);Buy to Close;1.0;$658.10;3/19/26 9:20 AM;$0.25;$8.91;0.0
21;testM(Moxie=-2.23);Buy to Open;1.0;$658.10;3/19/26 9:20 AM;;$7.71;1.0
22;testM(Moxie=-2.23);Sell to Close;-1.0;$658.10;3/19/26 9:25 AM;$0.00;$8.91;0.0
23;testM(Moxie=-2.23);Sell to Open;-1.0;$658.10;3/19/26 9:25 AM;;$10.68;-1.0
24;testM(Moxie=-2.23);Buy to Close;1.0;$656.93;3/19/26 9:30 AM;$1.17;$10.08;0.0
25;testM(Moxie=-2.23);Buy to Open;1.0;$656.93;3/19/26 9:30 AM;;$11.59;1.0
26;testM(Moxie=-2.23);Sell to Close;-1.0;$656.93;3/19/26 9:35 AM;$0.00;$10.08;0.0
27;testM(Moxie=-2.23);Sell to Open;-1.0;$656.93;3/19/26 9:35 AM;;$9.66;-1.0
28;testM(Moxie=-1.97);Buy to Close;1.0;$658.43;3/19/26 9:40 AM;($1.50);$8.58;0.0
29;testM(Moxie=-1.97);Buy to Open;1.0;$658.43;3/19/26 9:40 AM;;$7.59;1.0
30;testM(Moxie=-1.97);Sell to Close;-1.0;$658.43;3/19/26 9:45 AM;$0.00;$8.58;0.0
31;testM(Moxie=-1.97);Sell to Open;-1.0;$658.43;3/19/26 9:45 AM;;$8.99;-1.0
32;testM(Moxie=-1.58);Buy to Close;1.0;$657.48;3/19/26 9:50 AM;$0.95;$9.53;0.0
33;testM(Moxie=-1.58);Buy to Open;1.0;$657.48;3/19/26 9:50 AM;;$9.91;1.0
34;testM(Moxie=-1.58);Sell to Close;-1.0;$657.48;3/19/26 9:55 AM;$0.00;$9.53;0.0
35;testM(Moxie=-1.58);Sell to Open;-1.0;$657.48;3/19/26 9:55 AM;;$9.21;-1.0
36;testM(Moxie=-1.58);Buy to Close;1.0;$657.86;3/19/26 10:00 AM;($0.38);$9.15;0.0
37;testM(Moxie=-1.58);Buy to Open;1.0;$657.86;3/19/26 10:00 AM;;$9.85;1.0
38;testM(Moxie=-1.58);Sell to Close;-1.0;$657.86;3/19/26 10:05 AM;$0.00;$9.15;0.0
39;testM(Moxie=-1.58);Sell to Open;-1.0;$657.86;3/19/26 10:05 AM;;$8.21;-1.0
40;testM(Moxie=-0.89);Buy to Close;1.0;$658.56;3/19/26 10:10 AM;($0.70);$8.45;0.0
41;testM(Moxie=-0.89);Buy to Open;1.0;$658.56;3/19/26 10:10 AM;;$9.25;1.0
42;testM(Moxie=-0.89);Sell to Close;-1.0;$658.56;3/19/26 10:15 AM;$0.00;$8.45;0.0
43;testM(Moxie=-0.89);Sell to Open;-1.0;$658.56;3/19/26 10:15 AM;;$8.90;-1.0
44;testM(Moxie=-0.66);Buy to Close;1.0;$659.36;3/19/26 10:20 AM;($0.80);$7.65;0.0
45;testM(Moxie=-0.66);Buy to Open;1.0;$659.36;3/19/26 10:20 AM;;$5.82;1.0
46;testM(Moxie=-0.66);Sell to Close;-1.0;$659.36;3/19/26 10:25 AM;$0.00;$7.65;0.0
47;testM(Moxie=-0.66);Sell to Open;-1.0;$659.36;3/19/26 10:25 AM;;$9.29;-1.0
48;testM(Moxie=-0.66);Buy to Close;1.0;$657.54;3/19/26 10:30 AM;$1.82;$9.47;0.0
49;testM(Moxie=-0.66);Buy to Open;1.0;$657.54;3/19/26 10:30 AM;;$8.74;1.0
50;testM(Moxie=-0.66);Sell to Close;-1.0;$657.54;3/19/26 10:35 AM;$0.00;$9.47;0.0
51;testM(Moxie=-0.66);Sell to Open;-1.0;$657.54;3/19/26 10:35 AM;;$10.15;-1.0
52;testM(Moxie=-0.65);Buy to Close;1.0;$656.79;3/19/26 10:40 AM;$0.75;$10.22;0.0
53;testM(Moxie=-0.65);Buy to Open;1.0;$656.79;3/19/26 10:40 AM;;$9.94;1.0
54;testM(Moxie=-0.65);Sell to Close;-1.0;$656.79;3/19/26 10:45 AM;$0.00;$10.22;0.0
55;testM(Moxie=-0.65);Sell to Open;-1.0;$656.79;3/19/26 10:45 AM;;$10.04;-1.0
56;testM(Moxie=-0.27);Buy to Close;1.0;$656.51;3/19/26 10:50 AM;$0.28;$10.50;0.0
57;testM(Moxie=-0.27);Buy to Open;1.0;$656.51;3/19/26 10:50 AM;;$10.68;1.0
58;testM(Moxie=-0.27);Sell to Close;-1.0;$656.51;3/19/26 10:55 AM;$0.00;$10.50;0.0
59;testM(Moxie=-0.27);Sell to Open;-1.0;$656.51;3/19/26 10:55 AM;;$9.09;-1.0
60;testM(Moxie=-0.27);Buy to Close;1.0;$656.70;3/19/26 11:00 AM;($0.19);$10.31;0.0
61;testM(Moxie=-0.27);Buy to Open;1.0;$656.70;3/19/26 11:00 AM;;$11.98;1.0
62;testM(Moxie=-0.27);Sell to Close;-1.0;$656.70;3/19/26 11:05 AM;$0.00;$10.31;0.0
63;testM(Moxie=-0.27);Sell to Open;-1.0;$656.70;3/19/26 11:05 AM;;$8.51;-1.0
64;testM(Moxie=0.03);Buy to Close;1.0;$658.37;3/19/26 11:10 AM;($1.67);$8.64;0.0
65;testM(Moxie=0.03);Buy to Open;1.0;$658.37;3/19/26 11:10 AM;;$8.09;1.0
66;testM(Moxie=0.03);Sell to Close;-1.0;$658.37;3/19/26 11:15 AM;$0.00;$8.64;0.0
67;testM(Moxie=0.03);Sell to Open;-1.0;$658.37;3/19/26 11:15 AM;;$9.45;-1.0
68;testM(Moxie=0.31);Buy to Close;1.0;$657.83;3/19/26 11:20 AM;$0.54;$9.18;0.0
69;testM(Moxie=0.31);Buy to Open;1.0;$657.83;3/19/26 11:20 AM;;$8.89;1.0
70;testM(Moxie=0.31);Sell to Close;-1.0;$657.83;3/19/26 11:25 AM;$0.00;$9.18;0.0
71;testM(Moxie=0.31);Sell to Open;-1.0;$657.83;3/19/26 11:25 AM;;$9.06;-1.0
72;testM(Moxie=0.31);Buy to Close;1.0;$657.53;3/19/26 11:30 AM;$0.30;$9.48;0.0
73;testM(Moxie=0.31);Buy to Open;1.0;$657.53;3/19/26 11:30 AM;;$9.79;1.0
74;testM(Moxie=0.31);Sell to Close;-1.0;$657.53;3/19/26 11:35 AM;$0.00;$9.48;0.0
75;testM(Moxie=0.31);Sell to Open;-1.0;$657.53;3/19/26 11:35 AM;;$9.00;-1.0
76;testM(Moxie=0.58);Buy to Close;1.0;$657.84;3/19/26 11:40 AM;($0.31);$9.17;0.0
77;testM(Moxie=0.58);Buy to Open;1.0;$657.84;3/19/26 11:40 AM;;$9.52;1.0
78;testM(Moxie=0.58);Sell to Close;-1.0;$657.84;3/19/26 11:45 AM;$0.00;$9.17;0.0
79;testM(Moxie=0.58);Sell to Open;-1.0;$657.84;3/19/26 11:45 AM;;$9.39;-1.0
80;testM(Moxie=0.59);Buy to Close;1.0;$658.20;3/19/26 11:50 AM;($0.36);$8.81;0.0
81;testM(Moxie=0.59);Buy to Open;1.0;$658.20;3/19/26 11:50 AM;;$7.65;1.0
82;testM(Moxie=0.59);Sell to Close;-1.0;$658.20;3/19/26 11:55 AM;$0.00;$8.81;0.0
83;testM(Moxie=0.59);Sell to Open;-1.0;$658.20;3/19/26 11:55 AM;;$9.84;-1.0
84;testM(Moxie=0.59);Buy to Close;1.0;$657.04;3/19/26 12:00 PM;$1.16;$9.97;0.0
85;testM(Moxie=0.59);Buy to Open;1.0;$657.04;3/19/26 12:00 PM;;$9.48;1.0
86;testM(Moxie=0.59);Sell to Close;-1.0;$657.04;3/19/26 12:05 PM;$0.00;$9.97;0.0
87;testM(Moxie=0.59);Sell to Open;-1.0;$657.04;3/19/26 12:05 PM;;$11.15;-1.0
88;testM(Moxie=0.37);Buy to Close;1.0;$656.55;3/19/26 12:10 PM;$0.49;$10.46;0.0
89;testM(Moxie=0.37);Buy to Open;1.0;$656.55;3/19/26 12:10 PM;;$9.74;1.0
90;testM(Moxie=0.37);Sell to Close;-1.0;$656.55;3/19/26 12:15 PM;$0.00;$10.46;0.0
91;testM(Moxie=0.37);Sell to Open;-1.0;$656.55;3/19/26 12:15 PM;;$10.12;-1.0
92;testM(Moxie=0.53);Buy to Close;1.0;$655.82;3/19/26 12:20 PM;$0.73;$11.19;0.0
93;testM(Moxie=0.53);Buy to Open;1.0;$655.82;3/19/26 12:20 PM;;$12.61;1.0
94;testM(Moxie=0.53);Sell to Close;-1.0;$655.82;3/19/26 12:25 PM;$0.00;$11.19;0.0
95;testM(Moxie=0.53);Sell to Open;-1.0;$655.82;3/19/26 12:25 PM;;$9.89;-1.0
96;testM(Moxie=0.53);Buy to Close;1.0;$657.24;3/19/26 12:30 PM;($1.42);$9.77;0.0
97;testM(Moxie=0.53);Buy to Open;1.0;$657.24;3/19/26 12:30 PM;;$9.30;1.0
98;testM(Moxie=0.53);Sell to Close;-1.0;$657.24;3/19/26 12:35 PM;$0.00;$9.77;0.0
99;testM(Moxie=0.53);Sell to Open;-1.0;$657.24;3/19/26 12:35 PM;;$10.71;-1.0
100;testM(Moxie=0.55);Buy to Close;1.0;$656.75;3/19/26 12:40 PM;$0.49;$10.26;0.0
101;testM(Moxie=0.55);Buy to Open;1.0;$656.75;3/19/26 12:40 PM;;$10.05;1.0
102;testM(Moxie=0.55);Sell to Close;-1.0;$656.75;3/19/26 12:45 PM;$0.00;$10.26;0.0
103;testM(Moxie=0.55);Sell to Open;-1.0;$656.75;3/19/26 12:45 PM;;$10.28;-1.0
104;testM(Moxie=0.73);Buy to Close;1.0;$656.56;3/19/26 12:50 PM;$0.20;$10.46;0.0
105;testM(Moxie=0.73);Buy to Open;1.0;$656.56;3/19/26 12:50 PM;;$11.63;1.0
106;testM(Moxie=0.73);Sell to Close;-1.0;$656.56;3/19/26 12:55 PM;$0.00;$10.46;0.0
107;testM(Moxie=0.73);Sell to Open;-1.0;$656.56;3/19/26 12:55 PM;;$9.77;-1.0
108;testM(Moxie=0.73);Buy to Close;1.0;$657.73;3/19/26 1:00 PM;($1.17);$9.28;0.0
109;testM(Moxie=0.73);Buy to Open;1.0;$657.73;3/19/26 1:00 PM;;$8.28;1.0
110;testM(Moxie=0.73);Sell to Close;-1.0;$657.73;3/19/26 1:05 PM;$0.00;$9.28;0.0
111;testM(Moxie=0.73);Sell to Open;-1.0;$657.73;3/19/26 1:05 PM;;$9.77;-1.0
112;testM(Moxie=1.07);Buy to Close;1.0;$656.73;3/19/26 1:10 PM;$1.00;$10.28;0.0
113;testM(Moxie=1.07);Buy to Open;1.0;$656.73;3/19/26 1:10 PM;;$11.91;1.0
114;testM(Moxie=1.07);Sell to Close;-1.0;$656.73;3/19/26 1:15 PM;$0.00;$10.28;0.0
115;testM(Moxie=1.07);Sell to Open;-1.0;$656.73;3/19/26 1:15 PM;;$8.83;-1.0
116;testM(Moxie=1.07);Buy to Close;1.0;$658.36;3/19/26 1:20 PM;($1.63);$8.65;0.0
117;testM(Moxie=1.07);Buy to Open;1.0;$658.36;3/19/26 1:20 PM;;$8.12;1.0
118;testM(Moxie=1.07);Sell to Close;-1.0;$658.36;3/19/26 1:25 PM;$0.00;$8.65;0.0
119;testM(Moxie=1.07);Sell to Open;-1.0;$658.36;3/19/26 1:25 PM;;$9.84;-1.0
120;testM(Moxie=1.07);Buy to Close;1.0;$657.82;3/19/26 1:30 PM;$0.54;$9.19;0.0
121;testM(Moxie=1.07);Buy to Open;1.0;$657.82;3/19/26 1:30 PM;;$8.56;1.0
122;testM(Moxie=1.07);Sell to Close;-1.0;$657.82;3/19/26 1:35 PM;$0.00;$9.19;0.0
123;testM(Moxie=1.07);Sell to Open;-1.0;$657.82;3/19/26 1:35 PM;;$10.21;-1.0
124;testM(Moxie=0.93);Buy to Close;1.0;$657.19;3/19/26 1:40 PM;$0.63;$9.82;0.0
125;testM(Moxie=0.93);Buy to Open;1.0;$657.19;3/19/26 1:40 PM;;$9.11;1.0
126;testM(Moxie=0.93);Sell to Close;-1.0;$657.19;3/19/26 1:45 PM;$0.00;$9.82;0.0
127;testM(Moxie=0.93);Sell to Open;-1.0;$657.19;3/19/26 1:45 PM;;$10.36;-1.0
128;testM(Moxie=1.22);Buy to Close;1.0;$656.49;3/19/26 1:50 PM;$0.70;$10.52;0.0
129;testM(Moxie=1.22);Buy to Open;1.0;$656.49;3/19/26 1:50 PM;;$11.03;1.0
130;testM(Moxie=1.22);Sell to Close;-1.0;$656.49;3/19/26 1:55 PM;$0.00;$10.52;0.0
131;testM(Moxie=1.22);Sell to Open;-1.0;$656.49;3/19/26 1:55 PM;;$8.56;-1.0
132;testM(Moxie=1.22);Buy to Close;1.0;$657.02;3/19/26 2:00 PM;($0.53);$9.99;0.0
133;testM(Moxie=1.22);Buy to Open;1.0;$657.02;3/19/26 2:00 PM;;$13.33;1.0
134;testM(Moxie=1.22);Sell to Close;-1.0;$657.02;3/19/26 2:05 PM;$0.00;$9.99;0.0
135;testM(Moxie=1.22);Sell to Open;-1.0;$657.02;3/19/26 2:05 PM;;$5.30;-1.0
136;testM(Moxie=2.04);Buy to Close;1.0;$660.37;3/19/26 2:10 PM;($3.35);$6.64;0.0
137;testM(Moxie=2.04);Buy to Open;1.0;$660.37;3/19/26 2:10 PM;;$8.12;1.0
138;testM(Moxie=2.04);Sell to Close;-1.0;$660.37;3/19/26 2:15 PM;$0.00;$6.64;0.0
139;testM(Moxie=2.04);Sell to Open;-1.0;$660.37;3/19/26 2:15 PM;;$5.17;-1.0
140;testM(Moxie=2.19);Buy to Close;1.0;$661.87;3/19/26 2:20 PM;($1.50);$5.14;0.0
141;testM(Moxie=2.19);Buy to Open;1.0;$661.87;3/19/26 2:20 PM;;$3.89;1.0
142;testM(Moxie=2.19);Sell to Close;-1.0;$661.87;3/19/26 2:25 PM;$0.00;$5.14;0.0
143;testM(Moxie=2.19);Sell to Open;-1.0;$661.87;3/19/26 2:25 PM;;$6.76;-1.0
144;testM(Moxie=2.19);Buy to Close;1.0;$660.62;3/19/26 2:30 PM;$1.25;$6.39;0.0
145;testM(Moxie=2.19);Buy to Open;1.0;$660.62;3/19/26 2:30 PM;;$5.71;1.0
146;testM(Moxie=2.19);Sell to Close;-1.0;$660.62;3/19/26 2:35 PM;$0.00;$6.39;0.0
147;testM(Moxie=2.19);Sell to Open;-1.0;$660.62;3/19/26 2:35 PM;;$6.68;-1.0
148;testM(Moxie=2.21);Buy to Close;1.0;$659.93;3/19/26 2:40 PM;$0.69;$7.08;0.0
149;testM(Moxie=2.21);Buy to Open;1.0;$659.93;3/19/26 2:40 PM;;$7.42;1.0
150;testM(Moxie=2.21);Sell to Close;-1.0;$659.93;3/19/26 2:45 PM;$0.00;$7.08;0.0
151;testM(Moxie=2.21);Sell to Open;-1.0;$659.93;3/19/26 2:45 PM;;$7.00;-1.0
152;testM(Moxie=2.04);Buy to Close;1.0;$660.26;3/19/26 2:50 PM;($0.33);$6.75;0.0
153;testM(Moxie=2.04);Buy to Open;1.0;$660.26;3/19/26 2:50 PM;;$6.23;1.0
154;testM(Moxie=2.04);Sell to Close;-1.0;$660.26;3/19/26 2:55 PM;$0.00;$6.75;0.0
155;testM(Moxie=2.04);Sell to Open;-1.0;$660.26;3/19/26 2:55 PM;;$7.27;-1.0
156;testM(Moxie=2.04);Buy to Close;1.0;$659.75;3/20/26 8:30 AM;$0.51;$7.26;0.0
157;testM(Moxie=2.04);Buy to Open;1.0;$659.75;3/20/26 8:30 AM;;$2.57;1.0
158;testM(Moxie=2.04);Sell to Close;-1.0;$659.75;3/20/26 8:35 AM;$0.00;$7.26;0.0
159;testM(Moxie=2.04);Sell to Open;-1.0;$659.75;3/20/26 8:35 AM;;$12.17;-1.0
160;testM(Moxie=1.19);Buy to Close;1.0;$655.06;3/20/26 8:40 AM;$4.69;$11.95;0.0
161;testM(Moxie=1.19);Buy to Open;1.0;$655.06;3/20/26 8:40 AM;;$13.15;1.0
162;testM(Moxie=1.19);Sell to Close;-1.0;$655.06;3/20/26 8:45 AM;$0.00;$11.95;0.0
163;testM(Moxie=1.19);Sell to Open;-1.0;$655.06;3/20/26 8:45 AM;;$11.45;-1.0
164;testM(Moxie=0.03);Buy to Close;1.0;$656.25;3/20/26 8:50 AM;($1.19);$10.76;0.0
165;testM(Moxie=0.03);Buy to Open;1.0;$656.25;3/20/26 8:50 AM;;$9.02;1.0
166;testM(Moxie=0.03);Sell to Close;-1.0;$656.25;3/20/26 8:55 AM;$0.00;$10.76;0.0
167;testM(Moxie=0.03);Sell to Open;-1.0;$656.25;3/20/26 8:55 AM;;$13.86;-1.0
168;testM(Moxie=0.03);Buy to Close;1.0;$654.51;3/20/26 9:00 AM;$1.74;$12.50;0.0
169;testM(Moxie=0.03);Buy to Open;1.0;$654.51;3/20/26 9:00 AM;;$11.08;1.0
170;testM(Moxie=0.03);Sell to Close;-1.0;$654.51;3/20/26 9:05 AM;$0.00;$12.50;0.0
171;testM(Moxie=0.03);Sell to Open;-1.0;$654.51;3/20/26 9:05 AM;;$14.10;-1.0
172;testM(Moxie=-0.94);Buy to Close;1.0;$653.08;3/20/26 9:10 AM;$1.43;$13.93;0.0
173;testM(Moxie=-0.94);Buy to Open;1.0;$653.08;3/20/26 9:10 AM;;$12.62;1.0
174;testM(Moxie=-0.94);Sell to Close;-1.0;$653.08;3/20/26 9:15 AM;$0.00;$13.93;0.0
175;testM(Moxie=-0.94);Sell to Open;-1.0;$653.08;3/20/26 9:15 AM;;$14.83;-1.0
176;testM(Moxie=-1.45);Buy to Close;1.0;$651.75;3/20/26 9:20 AM;$1.33;$15.26;0.0
177;testM(Moxie=-1.45);Buy to Open;1.0;$651.75;3/20/26 9:20 AM;;$15.58;1.0
178;testM(Moxie=-1.45);Sell to Close;-1.0;$651.75;3/20/26 9:25 AM;$0.00;$15.26;0.0
179;testM(Moxie=-1.45);Sell to Open;-1.0;$651.75;3/20/26 9:25 AM;;$15.15;-1.0
180;testM(Moxie=-1.45);Buy to Close;1.0;$652.06;3/20/26 9:30 AM;($0.31);$14.95;0.0
181;testM(Moxie=-1.45);Buy to Open;1.0;$652.06;3/20/26 9:30 AM;;$16.07;1.0
182;testM(Moxie=-1.45);Sell to Close;-1.0;$652.06;3/20/26 9:35 AM;$0.00;$14.95;0.0
183;testM(Moxie=-1.45);Sell to Open;-1.0;$652.06;3/20/26 9:35 AM;;$14.51;-1.0
184;testM(Moxie=-1.56);Buy to Close;1.0;$653.18;3/20/26 9:40 AM;($1.12);$13.83;0.0
185;testM(Moxie=-1.56);Buy to Open;1.0;$653.18;3/20/26 9:40 AM;;$13.02;1.0
186;testM(Moxie=-1.56);Sell to Close;-1.0;$653.18;3/20/26 9:45 AM;$0.00;$13.83;0.0
187;testM(Moxie=-1.56);Sell to Open;-1.0;$653.18;3/20/26 9:45 AM;;$14.25;-1.0
188;testM(Moxie=-1.56);Buy to Close;1.0;$652.37;3/20/26 9:50 AM;$0.81;$14.64;0.0
189;testM(Moxie=-1.56);Buy to Open;1.0;$652.37;3/20/26 9:50 AM;;$13.56;1.0
190;testM(Moxie=-1.56);Sell to Close;-1.0;$652.37;3/20/26 9:55 AM;$0.00;$14.64;0.0
191;testM(Moxie=-1.56);Sell to Open;-1.0;$652.37;3/20/26 9:55 AM;;$14.89;-1.0
192;testM(Moxie=-1.56);Buy to Close;1.0;$651.31;3/20/26 10:00 AM;$1.06;$15.70;0.0
193;testM(Moxie=-1.56);Buy to Open;1.0;$651.31;3/20/26 10:00 AM;;$16.41;1.0
194;testM(Moxie=-1.56);Sell to Close;-1.0;$651.31;3/20/26 10:05 AM;$0.00;$15.70;0.0
195;testM(Moxie=-1.56);Sell to Open;-1.0;$651.31;3/20/26 10:05 AM;;$14.77;-1.0
196;testM(Moxie=-1.25);Buy to Close;1.0;$652.05;3/20/26 10:10 AM;($0.74);$14.96;0.0
197;testM(Moxie=-1.25);Buy to Open;1.0;$652.05;3/20/26 10:10 AM;;$16.03;1.0
198;testM(Moxie=-1.25);Sell to Close;-1.0;$652.05;3/20/26 10:15 AM;$0.00;$14.96;0.0
199;testM(Moxie=-1.25);Sell to Open;-1.0;$652.05;3/20/26 10:15 AM;;$14.86;-1.0
200;testM(Moxie=-1.17);Buy to Close;1.0;$653.13;3/20/26 10:20 AM;($1.08);$13.88;0.0
201;testM(Moxie=-1.17);Buy to Open;1.0;$653.13;3/20/26 10:20 AM;;$13.15;1.0
202;testM(Moxie=-1.17);Sell to Close;-1.0;$653.13;3/20/26 10:25 AM;$0.00;$13.88;0.0
203;testM(Moxie=-1.17);Sell to Open;-1.0;$653.13;3/20/26 10:25 AM;;$15.09;-1.0
204;testM(Moxie=-1.17);Buy to Close;1.0;$652.43;3/20/26 10:30 AM;$0.70;$14.58;0.0
205;testM(Moxie=-1.17);Buy to Open;1.0;$652.43;3/20/26 10:30 AM;;$14.71;1.0
206;testM(Moxie=-1.17);Sell to Close;-1.0;$652.43;3/20/26 10:35 AM;$0.00;$14.58;0.0
207;testM(Moxie=-1.17);Sell to Open;-1.0;$652.43;3/20/26 10:35 AM;;$14.71;-1.0
208;testM(Moxie=-0.89);Buy to Close;1.0;$652.57;3/20/26 10:40 AM;($0.14);$14.44;0.0
209;testM(Moxie=-0.89);Buy to Open;1.0;$652.57;3/20/26 10:40 AM;;$14.49;1.0
210;testM(Moxie=-0.89);Sell to Close;-1.0;$652.57;3/20/26 10:45 AM;$0.00;$14.44;0.0
211;testM(Moxie=-0.89);Sell to Open;-1.0;$652.57;3/20/26 10:45 AM;;$14.52;-1.0
212;testM(Moxie=-0.55);Buy to Close;1.0;$652.59;3/20/26 10:50 AM;($0.02);$14.42;0.0
213;testM(Moxie=-0.55);Buy to Open;1.0;$652.59;3/20/26 10:50 AM;;$14.76;1.0
214;testM(Moxie=-0.55);Sell to Close;-1.0;$652.59;3/20/26 10:55 AM;$0.00;$14.42;0.0
215;testM(Moxie=-0.55);Sell to Open;-1.0;$652.59;3/20/26 10:55 AM;;$14.06;-1.0
216;testM(Moxie=-0.55);Buy to Close;1.0;$652.93;3/20/26 11:00 AM;($0.34);$14.08;0.0
217;testM(Moxie=-0.55);Buy to Open;1.0;$652.93;3/20/26 11:00 AM;;$14.84;1.0
218;testM(Moxie=-0.55);Sell to Close;-1.0;$652.93;3/20/26 11:05 AM;$0.00;$14.08;0.0
219;testM(Moxie=-0.55);Sell to Open;-1.0;$652.93;3/20/26 11:05 AM;;$13.84;-1.0
220;testM(Moxie=-0.18);Buy to Close;1.0;$653.68;3/20/26 11:10 AM;($0.75);$13.33;0.0
221;testM(Moxie=-0.18);Buy to Open;1.0;$653.68;3/20/26 11:10 AM;;$13.00;1.0
222;testM(Moxie=-0.18);Sell to Close;-1.0;$653.68;3/20/26 11:15 AM;$0.00;$13.33;0.0
223;testM(Moxie=-0.18);Sell to Open;-1.0;$653.68;3/20/26 11:15 AM;;$13.21;-1.0
224;testM(Moxie=0.06);Buy to Close;1.0;$653.35;3/20/26 11:20 AM;$0.33;$13.66;0.0
225;testM(Moxie=0.06);Buy to Open;1.0;$653.35;3/20/26 11:20 AM;;$13.91;1.0
226;testM(Moxie=0.06);Sell to Close;-1.0;$653.35;3/20/26 11:25 AM;$0.00;$13.66;0.0
227;testM(Moxie=0.06);Sell to Open;-1.0;$653.35;3/20/26 11:25 AM;;$13.91;-1.0
228;testM(Moxie=0.06);Buy to Close;1.0;$653.59;3/20/26 11:30 AM;($0.24);$13.42;0.0
229;testM(Moxie=0.06);Buy to Open;1.0;$653.59;3/20/26 11:30 AM;;$12.42;1.0
230;testM(Moxie=0.06);Sell to Close;-1.0;$653.59;3/20/26 11:35 AM;$0.00;$13.42;0.0
231;testM(Moxie=0.06);Sell to Open;-1.0;$653.59;3/20/26 11:35 AM;;$14.53;-1.0
232;testM(Moxie=0.14);Buy to Close;1.0;$652.60;3/20/26 11:40 AM;$0.99;$14.41;0.0
233;testM(Moxie=0.14);Buy to Open;1.0;$652.60;3/20/26 11:40 AM;;$14.32;1.0
234;testM(Moxie=0.14);Sell to Close;-1.0;$652.60;3/20/26 11:45 AM;$0.00;$14.41;0.0
235;testM(Moxie=0.14);Sell to Open;-1.0;$652.60;3/20/26 11:45 AM;;$14.88;-1.0"""

# Parse: extract unique (timestamp, moxie) pairs
rows = []
for line in raw.strip().split("\n"):
    parts = line.split(";")
    if len(parts) < 6:
        continue
    # Extract moxie value
    strat = parts[1]
    m = re.search(r'Moxie=([-\d.]+)', strat)
    if not m:
        continue
    moxie = float(m.group(1))
    # Extract timestamp
    ts_str = parts[5].strip()
    ts = pd.to_datetime(ts_str)
    rows.append({"timestamp_cst": ts, "tos_moxie": moxie})

df = pd.DataFrame(rows)
# Keep unique timestamps (first occurrence per timestamp — they repeat due to open/close pairs)
df = df.drop_duplicates(subset="timestamp_cst", keep="first")
df = df.sort_values("timestamp_cst").reset_index(drop=True)

# Identify which 15-min bar each 5-min bar belongs to
# 15-min bars: :00, :15, :30, :45
df["htf_bar_cst"] = df["timestamp_cst"].dt.floor("15min")

# Show the Moxie value per 5-min bar grouped by 15-min period
print("=" * 80)
print("TOS MOXIE VALUES — SPY 5-min bars (CST)")
print("Moxie = HTF (15-min) value shown on each 5-min bar")
print("=" * 80)
print()
print(f"{'5-min Bar (CST)':>22}  {'TOS Moxie':>10}  {'15-min Period':>15}  {'Bar #':>5}")
print("-" * 60)

prev_htf = None
bar_num = 0
for _, row in df.iterrows():
    htf = row["htf_bar_cst"]
    if htf != prev_htf:
        bar_num = 1
        prev_htf = htf
        print()  # visual separator between 15-min groups
    else:
        bar_num += 1
    ts = row["timestamp_cst"].strftime("%m/%d %I:%M %p")
    htf_str = htf.strftime("%I:%M %p")
    print(f"{ts:>22}  {row['tos_moxie']:>+10.2f}  {htf_str:>15}  {bar_num:>5}")

# Save to CSV
out = df[["timestamp_cst", "tos_moxie", "htf_bar_cst"]].copy()
out.to_csv("C:/Users/sambo/Projects/ClaudeCode/moxie-research/data/tos_moxie_values.csv", index=False)
print()
print(f"Saved {len(df)} unique 5-min bars to data/tos_moxie_values.csv")

# Key observation: show when Moxie value CHANGES (= 15-min bar boundary)
print()
print("=" * 80)
print("MOXIE VALUE CHANGES (15-min HTF bar boundaries)")
print("=" * 80)
print()
print(f"{'Time (CST)':>22}  {'Moxie':>10}  {'Prev':>10}  {'Note':>20}")
print("-" * 70)

prev_val = None
for _, row in df.iterrows():
    if row["tos_moxie"] != prev_val:
        ts = row["timestamp_cst"].strftime("%m/%d %I:%M %p")
        prev_str = f"{prev_val:+.2f}" if prev_val is not None else "---"
        note = "START" if prev_val is None else "HTF UPDATE"
        print(f"{ts:>22}  {row['tos_moxie']:>+10.2f}  {prev_str:>10}  {note:>20}")
        prev_val = row["tos_moxie"]
