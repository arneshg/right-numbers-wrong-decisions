# The BCG vaccine trials (Colditz et al. 1994), the standard worked example of the metafor documentation.
# Writes the log risk ratios and variances computed by metafor::escalc, so that the Python reference can be
# checked on a dataset with published results.
#
#   Rscript bcg_reference.R <output.csv>
suppressPackageStartupMessages(library(metafor))
args <- commandArgs(trailingOnly = TRUE)
dat <- escalc(measure = "RR", ai = tpos, bi = tneg, ci = cpos, di = cneg, data = dat.bcg)
write.csv(data.frame(set_id = "bcg", y = as.numeric(dat$yi), v = as.numeric(dat$vi)), args[1], row.names = FALSE)
res <- rma(yi, vi, data = dat, method = "REML")
cat(sprintf("BCG REML: mu=%.4f se=%.4f ci=[%.4f, %.4f] tau2=%.4f I2=%.2f Q=%.4f\n",
            as.numeric(res$beta), res$se, res$ci.lb, res$ci.ub, res$tau2, res$I2, res$QE))
