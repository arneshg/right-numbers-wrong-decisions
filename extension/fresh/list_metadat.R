# Lists the data sets of the R package metadat that hold study-level counts for a binary outcome in two arms,
# as candidates for a replication on evidence that is independent of the benchmark's source (IMPACT-HTA).
# Nothing is downloaded: metadat is installed with metafor.
#
#     Rscript extension/fresh/list_metadat.R
suppressPackageStartupMessages(library(metadat))
items <- data(package = "metadat")$results[, "Item"]
out <- list()
for (name in items) {
  d <- tryCatch(get(name, envir = asNamespace("metadat")), error = function(e) NULL)
  if (is.null(d) || !is.data.frame(d)) next
  cols <- tolower(names(d))
  kind <- NA
  if (all(c("ai", "bi", "ci", "di") %in% cols)) {
    kind <- "ai,bi,ci,di"
  } else if (all(c("ai", "n1i", "ci", "n2i") %in% cols)) {
    kind <- "ai,n1i,ci,n2i"
  } else if (all(c("tpos", "tneg", "cpos", "cneg") %in% cols)) {
    kind <- "tpos,tneg,cpos,cneg"
  } else if (all(c("ev.trt", "n.trt", "ev.ctrl", "n.ctrl") %in% cols)) {
    kind <- "ev.trt,n.trt,ev.ctrl,n.ctrl"
  }
  if (is.na(kind)) next
  rest <- setdiff(names(d), strsplit(kind, ",")[[1]])
  out[[length(out) + 1]] <- data.frame(
    dataset = name, rows = nrow(d), counts = kind,
    other = paste(head(rest, 9), collapse = " "), stringsAsFactors = FALSE
  )
}
res <- do.call(rbind, out)
res <- res[order(-res$rows), ]
cat(sprintf("%d of %d data sets hold two-arm binary counts\n", nrow(res), length(items)))
print(res, row.names = FALSE, right = FALSE)
