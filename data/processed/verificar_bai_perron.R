# Verificación de Bai y Perron con strucchange (Zeileis et al., 2002)
library(strucchange)
d <- read.csv("series_para_R.csv")
for (p in names(d)[-1]) {
  y <- ts(d[[p]], start = c(2020, 1), frequency = 12)
  bp <- breakpoints(y ~ 1, h = 0.15, breaks = 5)
  cat("\n", p, ": quiebres (BIC) =", breakdates(bp, breaks = which.min(summary(bp)$RSS["BIC", ]) - 1), "\n")
}
