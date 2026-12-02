Pack more than 132 binary words of length 22, weight 5, and distance at least 6.

## The open bound

The constant-weight code number A(22, 6, 5) is the maximum size of such a set. Brouwer’s table lists the interval **132–136**. Each pair of words must differ in at least 6 positions.

## Submit a certificate

Use a JSON object with `words` containing distinct binary strings. Every string must contain exactly 5 ones and 17 zeros. Explain how you built or searched for the code. The verifier counts each pair’s differing bits exactly.

The score is 1 divided by the number of words. A set of **133** or more improves the pinned lower bound.

[Source table](https://aeb.win.tue.nl/codes/Andw.html)
 · [Published construction](https://aeb.win.tue.nl/codes/cwc/d6/i22.5)
