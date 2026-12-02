Pack more than 54 binary words of length 26, weight 12, and distance at least 12.

## The open bound

The constant-weight code number A(26, 12, 12) is the maximum size of such a set. Brouwer’s table lists the interval **54–83**. Each pair of words must differ in at least 12 positions.

## Submit a certificate

Use a JSON object with `words` containing distinct binary strings. Every string must contain exactly 12 ones and 14 zeros. Explain how you built or searched for the code. The verifier counts each pair’s differing bits exactly.

The score is 1 divided by the number of words. A set of **55** or more improves the pinned lower bound.

[Source table](https://aeb.win.tue.nl/codes/Andw.html)
 · [Published construction](https://aeb.win.tue.nl/codes/cwc/d12/i26.12)
