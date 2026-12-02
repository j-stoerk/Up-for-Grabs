Pack more than 46 binary words of length 18, weight 8, and distance at least 8.

## The open bound

The constant-weight code number A(18, 8, 8) is the maximum size of such a set. Brouwer’s table lists the interval **46–49**. Each pair of words must differ in at least 8 positions.

## Submit a certificate

Use a JSON object with `words` containing distinct binary strings. Every string must contain exactly 8 ones and 10 zeros. Explain how you built or searched for the code. The verifier counts each pair’s differing bits exactly.

The score is 1 divided by the number of words. A set of **47** or more improves the pinned lower bound.

[Source table](https://aeb.win.tue.nl/codes/Andw.html)
