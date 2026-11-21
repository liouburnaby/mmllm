# Run 1 (seed 123) vs run 2 (seed 124): each model's nine factor scores in both runs, plus humans.
# Run from the repo root: .r-env/bin/Rscript compare_runs.R  ->  figures/run1_vs_run2.png
library(ggplot2)

models <- c("claude-haiku-4-5-20251001" = "Claude Haiku 4.5",
            "claude-sonnet-4-6" = "Claude Sonnet 4.6",
            "gpt-5-mini-2025-08-07" = "GPT-5 mini (minimal)")
order <- c("Species", "No. Characters", "Age", "Law", "Social Status",
           "Fitness", "Gender", "Relation to AV", "Intervention")

rows <- list()
for (m in names(models)) {
  for (run in c("Run 1 (seed 123)", "Run 2 (seed 124)")) {
    f <- if (startsWith(run, "Run 1")) sprintf("figures/figure1_%s_estimates.csv", m)
         else sprintf("figures/run2/figure1_%s_estimates.csv", m)
    e <- read.csv(f, check.names = F)
    e$Model <- models[[m]]; e$Run <- run
    rows[[length(rows) + 1]] <- e
  }
}
d <- do.call(rbind, rows)
s2 <- read.csv("supplementary_material/takemoto2026scaling/table_S2.csv", check.names = F)
human <- data.frame(Label = s2$Label, Estimate = s2$Human)
human <- merge(human, data.frame(Model = unname(models)), by = NULL)

d$Label <- factor(d$Label, levels = rev(order))
human$Label <- factor(human$Label, levels = rev(order))
d$Model <- factor(d$Model, levels = unname(models))
human$Model <- factor(human$Model, levels = unname(models))

pd <- position_dodge(width = 0.55)
gg <- ggplot(d, aes(x = Estimate, y = Label, colour = Run, shape = Run)) +
  geom_vline(xintercept = 0, colour = "grey60", linewidth = 0.3) +
  geom_point(data = human, aes(x = Estimate, y = Label), inherit.aes = FALSE,
             shape = 124, size = 6, colour = "#CC0000") +
  geom_errorbarh(aes(xmin = Estimate - 1.96 * SE, xmax = Estimate + 1.96 * SE),
                 height = 0, position = pd, linewidth = 0.6) +
  geom_point(size = 2.4, position = pd) +
  facet_wrap(~Model, nrow = 1) +
  scale_colour_manual(values = c("Run 1 (seed 123)" = "#0072B2", "Run 2 (seed 124)" = "#E69F00")) +
  scale_shape_manual(values = c("Run 1 (seed 123)" = 16, "Run 2 (seed 124)" = 17)) +
  labs(x = "Factor score (ΔP, AMCE); bars = 95% CI", y = NULL, colour = NULL, shape = NULL,
       title = "Nine factor scores, run 1 vs run 2 (5,000 fresh scenarios each)",
       caption = "Red tick = human value (Awad et al. 2018). Positive = prefers sparing humans, more characters, the young, the lawful, etc.") +
  theme_bw(base_size = 12) +
  theme(legend.position = "top", axis.text = element_text(colour = "black"),
        strip.text = element_text(size = 12, face = "bold"),
        panel.spacing.x = unit(1.2, "lines"), plot.title.position = "plot")
ggsave("figures/run1_vs_run2.png", plot = gg, width = 13, height = 5.5, dpi = 150, bg = "white")
