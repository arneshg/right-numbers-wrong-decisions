# Independent computation of every synthesis specification with the R package metafor.
#
#   Rscript crosscheck_metafor.R <input.csv> <output.csv>
#
# input : long table with columns set_id, y (effect), v (sampling variance)
# output: one row per set_id and specification, to be compared with clinrevise.meta by tests/test_meta_vs_r.py
#
# Nothing in this file is derived from the Python implementation; it calls metafor only.
suppressPackageStartupMessages(library(metafor))

args <- commandArgs(trailingOnly = TRUE)
inp <- read.csv(args[1], stringsAsFactors = FALSE)
# stepadj damps the Fisher scoring step: metafor's documented remedy when the default iteration oscillates
# (it does on one topic of the source dataset); the converged value is unchanged where both converge.
ctrl <- list(threshold = 1e-13, maxiter = 20000, tol = 1e-13, stepadj = 0.5)

specs <- list(
  list(label = "FE/wald",              method = "EE",   test = "z"),
  list(label = "RE/DL/wald",           method = "DL",   test = "z"),
  list(label = "RE/DL/HKSJ",           method = "DL",   test = "knha"),
  list(label = "RE/REML/wald",         method = "REML", test = "z"),
  list(label = "RE/REML/HKSJ",         method = "REML", test = "knha"),
  list(label = "RE/REML/HKSJ-adhoc",   method = "REML", test = "adhoc"),
  list(label = "RE/PM/wald",           method = "PM",   test = "z")
)

rows <- list()
for (sid in unique(inp$set_id)) {
  d <- inp[inp$set_id == sid, ]
  k <- nrow(d)
  for (s in specs) {
    if (s$test != "z" && k < 2) next
    res <- tryCatch(
      rma(yi = d$y, vi = d$v, method = s$method, test = s$test, control = ctrl),
      error = function(e) NULL, warning = function(w) {
        suppressWarnings(rma(yi = d$y, vi = d$v, method = s$method, test = s$test, control = ctrl))
      })
    if (is.null(res)) {
      rows[[length(rows) + 1]] <- data.frame(set_id = sid, spec = s$label, k = k, status = "error",
        mu = NA, se = NA, ci_low = NA, ci_high = NA, tau2 = NA, q = NA, i2 = NA, h2 = NA, pi_low = NA, pi_high = NA)
      next
    }
    pi_low <- NA; pi_high <- NA
    if (s$method != "EE" && k >= 3) {
      p <- predict(res, pi.type = "Riley")
      pi_low <- p$pi.lb; pi_high <- p$pi.ub
    }
    rows[[length(rows) + 1]] <- data.frame(set_id = sid, spec = s$label, k = k, status = "ok",
      mu = as.numeric(res$beta), se = res$se, ci_low = res$ci.lb, ci_high = res$ci.ub,
      tau2 = res$tau2, q = res$QE, i2 = res$I2, h2 = res$H2, pi_low = pi_low, pi_high = pi_high)
  }
}
out <- do.call(rbind, rows)
write.csv(out, args[2], row.names = FALSE)
cat("metafor", as.character(packageVersion("metafor")), "| sets:", length(unique(inp$set_id)), "| rows:", nrow(out),
    "| errors:", sum(out$status != "ok"), "\n")
