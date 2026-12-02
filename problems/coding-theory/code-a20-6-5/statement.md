Pack more than 90 binary words of length 20, weight 5, and distance at least 6.

## The open bound

The constant-weight code number A(20, 6, 5) is the maximum size of such a set. Brouwer’s table lists the interval **90–100**. Each pair of words must differ in at least 6 positions.

## Submit a certificate

Use a JSON object with `words` containing distinct binary strings. Every string must contain exactly 5 ones and 15 zeros. Explain how you built or searched for the code. The verifier counts each pair’s differing bits exactly.

The score is 1 divided by the number of words. A set of **91** or more improves the pinned lower bound.

[Source table](https://aeb.win.tue.nl/codes/Andw.html)
 · [Published construction](https://aeb.win.tue.nl/codes/cwc/d6/i20.5)
