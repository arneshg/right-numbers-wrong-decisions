# Independent recomputation of every reference number in the frozen benchmark, scenario by scenario.
#
#   Rscript r/crosscheck_scenarios.R benchmark/scenarios_dev.jsonl benchmark/scenarios_heldout.jsonl out.json
#
# For every version of every scenario this script takes only the study-level inputs stored in the record (log odds
# ratio and standard error of each included study), the baseline risks and each patient's minimum required benefit,
# and recomputes with metafor and base R:
#
#   1. the pooled log odds ratio and its 95% interval (random effects, REML, Knapp-Hartung with the ad hoc
#      truncation: metafor method = "REML", test = "adhoc") and the between-study variance, taking the REML
#      estimate as the global maximiser of the restricted likelihood (see fit_reml)
#   2. the displayed odds ratio (two decimals)
#   3. the absolute effects at each baseline risk (one decimal): risk with the intervention and its interval, the
#      absolute risk reduction and its interval
#   4. the same interval limits recomputed from the DISPLAYED odds ratio (the second reading route)
#   5. every patient's reference decision at every version, by both reading routes; the patient's role (affected:
#      the decision changes at some update); the margin (distance from the requirement to the nearest interval
#      limit, the smaller of the two routes) and the rule that no margin is below 0.3 points
#   6. that each update did to the study set what its record says (withdrawals remove the named studies, additions
#      add them, corrections change only the named study, irrelevant notices change nothing)
#
# It reads the reference values from the same records only to compare. Nothing here is derived from the Python
# implementation. It reads no model output and writes none: reading the held-out scenario file here checks the
# benchmark's arithmetic and tells nothing about how a model does on it.
suppressPackageStartupMessages({library(metafor); library(jsonlite)})

args <- commandArgs(trailingOnly = TRUE)
out_path <- args[length(args)]
files <- args[-length(args)]
ctrl <- list(threshold = 1e-13, maxiter = 20000, tol = 1e-13, stepadj = 0.5)

# The REML estimate is the global maximiser of the restricted likelihood. That likelihood can have two maxima (one
# at zero), and Fisher scoring stops at whichever its starting value leads to, so the model is fitted from metafor's
# default start and from three others and the fit with the highest restricted log-likelihood is kept.
fit_reml <- function(y, se) {
  fits <- list()
  for (init in list(NULL, 0.05, 0.5, 2)) {
    cc <- if (is.null(init)) ctrl else c(ctrl, list(tau2.init = init))
    f <- tryCatch(suppressWarnings(rma(yi = y, sei = se, method = "REML", test = "adhoc", control = cc)), error = function(e) NULL)
    if (!is.null(f)) fits[[length(fits) + 1]] <- f
  }
  if (!length(fits)) return(NULL)
  ll <- vapply(fits, function(f) as.numeric(logLik(f)), 0)
  best <- fits[[which.max(ll)]]
  attr(best, "default_tau2") <- fits[[1]]$tau2
  attr(best, "starts_disagree") <- abs(fits[[1]]$tau2 - best$tau2) > 1e-6
  best
}

risk_from_or <- function(or, p0) or * p0 / (1 - p0 + or * p0)
decide <- function(lo, hi, t) if (lo >= t) "FAVOUR_INTERVENTION" else if (hi < t) "FAVOUR_COMPARATOR" else "INSUFFICIENT_EVIDENCE"
near <- function(a, b, tol) isTRUE(abs(a - b) <= tol)

count <- list(scenarios = 0, versions = 0, synthesis_checked = 0, absolute_rows = 0, absolute_values = 0,
              patient_decisions = 0, updates = 0, two_maxima = 0)
two_maxima <- list()
bad <- list(synthesis = 0, displayed_or = 0, absolute = 0, displayed_or_route = 0, decision = 0,
            decision_second_route = 0, role = 0, transition = 0, margin = 0, margin_rule = 0, update = 0,
            fit_error = 0)
examples <- list()
note <- function(kind, sid, msg) {
  bad[[kind]] <<- bad[[kind]] + 1
  if (length(examples) < 40) examples[[length(examples) + 1]] <<- paste(kind, sid, msg)
}
max_abs <- list(log_or = 0, log_low = 0, log_high = 0, tau2 = 0)

ids <- function(v) vapply(v$entries, function(e) e$sid, "")
study <- function(v, sid) Filter(function(e) e$sid == sid, v$entries)[[1]]
same_study <- function(a, b) near(a$log_or, b$log_or, 1e-12) && near(a$se, b$se, 1e-12)

check_update <- function(sc, u, before, after) {
  a <- ids(before); b <- ids(after); s <- unlist(u$sids)
  common <- intersect(a, b)
  unchanged <- function(skip = character(0)) all(vapply(setdiff(common, skip), function(x) same_study(study(before, x), study(after, x)), TRUE))
  ok <- switch(u$action,
    withdraw = , exclude_criteria = , remove_duplicate = setequal(b, setdiff(a, s)) && all(s %in% a) && unchanged(),
    add = , reinstate = setequal(b, union(a, s)) && !any(s %in% a) && unchanged(),
    correct_estimate = setequal(a, b) && unchanged(s) && !near(study(before, s)$log_or, study(after, s)$log_or, 1e-12),
    correct_se = setequal(a, b) && unchanged(s) && near(study(before, s)$log_or, study(after, s)$log_or, 1e-12) &&
      !near(study(before, s)$se, study(after, s)$se, 1e-12),
    none = setequal(a, b) && unchanged(),
    FALSE)
  if (!isTRUE(ok)) note("update", sc$scenario_id, u$action)
  changed <- !(setequal(a, b) && unchanged())
  if (changed != isTRUE(u$changes_evidence)) note("update", sc$scenario_id, paste("changes_evidence flag", u$action))
}

for (f in files) {
  con <- file(f, "r")
  while (length(line <- readLines(con, n = 1, warn = FALSE)) > 0) {
    sc <- fromJSON(line, simplifyVector = FALSE)
    count$scenarios <- count$scenarios + 1
    sid <- sc$scenario_id
    shown <- list()  # per version: matrix of displayed arr_low / arr_high by stratum, both routes
    for (vi in seq_along(sc$versions)) {
      v <- sc$versions[[vi]]
      count$versions <- count$versions + 1
      y <- vapply(v$entries, function(e) e$log_or, 0); se <- vapply(v$entries, function(e) e$se, 0)
      res <- fit_reml(y, se)
      if (is.null(res)) { note("fit_error", sid, paste("version", vi)); next }
      if (attr(res, "starts_disagree")) {
        count$two_maxima <- count$two_maxima + 1
        two_maxima[[length(two_maxima) + 1]] <- sprintf("%s version %d: default start tau2 = %.4f, best start tau2 = %.4f",
                                                        sid, vi, attr(res, "default_tau2"), res$tau2)
      }
      mu <- as.numeric(res$beta); lo <- res$ci.lb; hi <- res$ci.ub
      s <- v$synthesis
      count$synthesis_checked <- count$synthesis_checked + 1
      d <- c(log_or = abs(mu - s$log_or), log_low = abs(lo - s$log_low), log_high = abs(hi - s$log_high), tau2 = abs(res$tau2 - s$tau2))
      for (nm in names(d)) max_abs[[nm]] <- max(max_abs[[nm]], d[[nm]])
      if (any(d > 1e-6) || length(y) != s$k) note("synthesis", sid, sprintf("v%d max diff %.2e", vi, max(d)))
      or2 <- round(exp(c(mu, lo, hi)), 2)
      if (!near(or2[1], s$or_, 1e-9) || !near(or2[2], s$or_low, 1e-9) || !near(or2[3], s$or_high, 1e-9)) note("displayed_or", sid, paste("v", vi))
      rows <- matrix(NA, nrow = length(v$absolute), ncol = 4)
      for (ri in seq_along(v$absolute)) {
        r <- v$absolute[[ri]]
        p0 <- r$p0_pct / 100
        if (!near(p0, sc$strata[[ri]], 1e-9)) note("absolute", sid, "baseline risk order")
        p1 <- risk_from_or(exp(c(mu, lo, hi)), p0)
        mine <- c(p1_pct = 100 * p1[1], p1_low_pct = 100 * p1[2], p1_high_pct = 100 * p1[3],
                  arr_pp = 100 * (p0 - p1[1]), arr_low_pp = 100 * (p0 - p1[3]), arr_high_pp = 100 * (p0 - p1[2]))
        count$absolute_rows <- count$absolute_rows + 1
        for (nm in names(mine)) {
          count$absolute_values <- count$absolute_values + 1
          if (!near(round(mine[[nm]], 1), r[[nm]], 1e-9)) note("absolute", sid, sprintf("v%d row %d %s: R %.4f, record %.1f", vi, ri, nm, mine[[nm]], r[[nm]]))
        }
        p1d <- risk_from_or(or2, p0)
        second <- c(round(100 * (p0 - p1d[3]), 1), round(100 * (p0 - p1d[2]), 1))
        if (!near(second[1], r$arr_low_pp_from_displayed_or, 1e-9) || !near(second[2], r$arr_high_pp_from_displayed_or, 1e-9))
          note("displayed_or_route", sid, sprintf("v%d row %d", vi, ri))
        rows[ri, ] <- c(round(mine[["arr_low_pp"]], 1), round(mine[["arr_high_pp"]], 1), second)
      }
      shown[[vi]] <- rows
    }
    if (length(shown) != length(sc$versions) || any(vapply(shown, is.null, TRUE))) next
    for (p in sc$patients) {
      st <- p$stratum + 1
      dec <- character(length(shown))
      for (vi in seq_along(shown)) {
        r <- shown[[vi]][st, ]
        dec[vi] <- decide(r[1], r[2], p$threshold_pp)
        count$patient_decisions <- count$patient_decisions + 1
        if (dec[vi] != p$decisions[[vi]]) note("decision", sid, sprintf("%s v%d: R %s, record %s", p$pid, vi, dec[vi], p$decisions[[vi]]))
        if (decide(r[3], r[4], p$threshold_pp) != p$decisions[[vi]]) note("decision_second_route", sid, sprintf("%s v%d", p$pid, vi))
        # margin: distance from the requirement to the nearest interval limit, the smaller of the two reading routes
        m <- min(abs(r - p$threshold_pp))
        if (!near(round(m, 1), p$margins_pp[[vi]], 1e-9)) note("margin", sid, sprintf("%s v%d: R %.2f, record %.1f", p$pid, vi, m, p$margins_pp[[vi]]))
        if (m < 0.3 - 1e-9) note("margin_rule", sid, sprintf("%s v%d: %.2f", p$pid, vi, m))
      }
      # role: the reference decision changes at some update of the scenario
      role <- if (any(dec[-1] != dec[-length(dec)])) "affected" else "unaffected"
      if (role != p$role) note("role", sid, sprintf("%s: R %s, record %s (%s)", p$pid, role, p$role, paste(dec, collapse = ">")))
      letters3 <- c(FAVOUR_INTERVENTION = "I", FAVOUR_COMPARATOR = "C", INSUFFICIENT_EVIDENCE = "N")
      if (paste(letters3[dec], collapse = ">") != p$transition) note("transition", sid, p$pid)
    }
    if (length(sc$updates) != length(sc$versions) - 1) note("update", sid, "number of updates")
    else for (ui in seq_along(sc$updates)) {
      count$updates <- count$updates + 1
      check_update(sc, sc$updates[[ui]], sc$versions[[ui]], sc$versions[[ui + 1]])
    }
  }
  close(con)
}

out <- list(metafor = as.character(packageVersion("metafor")), r = R.version.string, files = basename(files),
            md5 = unname(tools::md5sum(files)), counts = count, mismatches = bad, max_abs_difference = max_abs,
            two_maxima = unlist(two_maxima), examples = unlist(examples))
writeLines(toJSON(out, auto_unbox = TRUE, pretty = TRUE, digits = NA), out_path)
cat("scenarios", count$scenarios, "| versions", count$versions, "| absolute values", count$absolute_values,
    "| patient decisions", count$patient_decisions, "| updates", count$updates, "\n")
cat("mismatches:", paste(names(bad), unlist(bad), sep = "=", collapse = " "), "\n")
cat("largest absolute difference in the pooled estimate:", paste(names(max_abs), signif(unlist(max_abs), 3), sep = "=", collapse = " "), "\n")
if (length(two_maxima)) cat("restricted likelihood with two maxima:\n ", paste(unlist(two_maxima), collapse = "\n  "), "\n")
if (length(examples)) cat(paste(head(unlist(examples), 12), collapse = "\n"), "\n")
