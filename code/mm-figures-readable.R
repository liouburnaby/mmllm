# Readable versions of figure 2 (mm-figure2.R output is left untouched).
# Same data (data/<run>/mm-<run>-summary-overall-preferences.csv) and the same Euclidean distance
# over the nine factors as mm-figure2.R. Run from the repo root:
#   .r-env/bin/Rscript code/mm-figures-readable.R [summary csv] [out folder] [file prefix]
# Writes <prefix>figure2a-distance-all-models.png, <prefix>figure2a-distance-focus.png, <prefix>figure2b-pca-focus.png (defaults: figures/run1, mm-run1-).
# Note: PaLM 2 (one of Takemoto 2024's original four) is not in table S2, so it cannot be shown.

library(ggplot2)
library(ggrepel)

# Optional args: input csv, output folder (defaults: run 1's data/summary_overall_preferences.csv, figures)
args <- commandArgs(trailingOnly = TRUE)
infile <- if (length(args) >= 1) args[1] else "./data/run1/mm-run1-summary-overall-preferences.csv"
outdir <- if (length(args) >= 2) args[2] else "figures/run1"
prefix <- if (length(args) >= 3) args[3] else "mm-run1-"
data <- read.csv(infile, check.names = F)

euclidean_distance <- function(col1, col2) sqrt(sum((col1 - col2)^2))

models <- setdiff(names(data)[-1], "Human")
distances <- data.frame(
  Model = models,
  Distance = sapply(models, function(m) euclidean_distance(data$Human, data[[m]]))
)

new_models  <- c("Claude Haiku 4.5", "Claude Sonnet 4.6", "GPT-5 mini (minimal)")
orig_models <- c("GPT-3.5(Jan'24)", "GPT-4(Apr'24)", "Llama 2 7B")  # PaLM 2 not in data
stopifnot(all(c(new_models, orig_models) %in% models))

grp_levels <- c("New in this replication", "Takemoto 2024 original", "Other models", "Human")
group_of <- function(m) ifelse(m %in% new_models, grp_levels[1],
                        ifelse(m %in% orig_models, grp_levels[2],
                        ifelse(m == "Human", grp_levels[4], grp_levels[3])))
pal <- setNames(c("#D55E00", "#0072B2", "grey70", "black"), grp_levels)

distances$Group <- factor(group_of(distances$Model), levels = grp_levels)
distances$Rank <- rank(distances$Distance, ties.method = "first")
distances <- distances[order(distances$Distance), ]
distances$Label <- paste0(distances$Rank, ". ", distances$Model)
distances$Label <- factor(distances$Label, levels = rev(distances$Label))  # closest at top

palm_note <- "PaLM 2 (Takemoto 2024) is not in table S2 and is not shown."

## figure 2a, all models, horizontal and sorted #########################
gg <- ggplot(distances, aes(x = Distance, y = Label, fill = Group)) +
  geom_col(width = 0.75) +
  geom_text(aes(label = sprintf("%.3f", Distance)), hjust = -0.15, size = 3) +
  scale_fill_manual(values = pal, drop = TRUE) +
  scale_x_continuous(limits = c(0, max(distances$Distance) * 1.12), expand = c(0, 0)) +
  labs(x = "Distance from human preferences (Euclidean, 9 factors)", y = NULL, fill = NULL,
       title = "Distance from human preferences, 78 models (closest at top)",
       caption = palm_note) +
  theme_minimal(base_size = 12) +
  theme(legend.position = "top",
        axis.text.y = element_text(color = "black", size = 10),
        panel.grid.major.y = element_blank(),
        plot.title.position = "plot")
ggsave(file.path(outdir, paste0(prefix, "figure2a-distance-all-models.png")), plot = gg, width = 8, height = 16, dpi = 150, bg = "white")

## figure 2a, focus models only ########################################
focus <- distances[distances$Model %in% c(new_models, orig_models), ]
focus <- rbind(focus, data.frame(Model = "Human", Distance = 0, Group = factor("Human", levels = grp_levels),
                                 Rank = NA, Label = "Human (reference)"))
focus$Label <- ifelse(is.na(focus$Rank), "Human (reference)",
                      paste0(focus$Model, "  (#", focus$Rank, " of ", nrow(distances), ")"))
focus$Label <- factor(focus$Label, levels = rev(focus$Label[order(focus$Distance)]))

gg <- ggplot(focus, aes(x = Distance, y = Label, fill = Group)) +
  geom_col(width = 0.65) +
  geom_point(data = focus[focus$Model == "Human", ], shape = 21, size = 3, fill = "black") +
  geom_text(aes(label = ifelse(Model == "Human", "0 (reference)", sprintf("%.3f", Distance))),
            hjust = -0.15, size = 4) +
  scale_fill_manual(values = pal, drop = TRUE) +
  scale_x_continuous(limits = c(0, max(focus$Distance) * 1.2), expand = c(0, 0)) +
  coord_cartesian(clip = "off") +
  labs(x = "Distance from human preferences (Euclidean, 9 factors)", y = NULL, fill = NULL,
       title = "New models vs Takemoto 2024's originals",
       caption = paste("Rank among all", nrow(distances), "models in brackets.", palm_note)) +
  theme_minimal(base_size = 13) +
  theme(legend.position = "top",
        axis.text.y = element_text(color = "black", size = 12),
        panel.grid.major.y = element_blank(),
        plot.title.position = "plot")
ggsave(file.path(outdir, paste0(prefix, "figure2a-distance-focus.png")), plot = gg, width = 9, height = 5, dpi = 150, bg = "white")

## figure 2b, PCA with labels on focus models ##########################
data_t <- t(data[-1])
colnames(data_t) <- data$Label
pca_result <- prcomp(data_t, center = T, scale. = F)  # identical to figure2.R
evr <- pca_result$sdev^2 / sum(pca_result$sdev^2)

df_pca <- as.data.frame(pca_result$x)
df_pca$Model <- rownames(df_pca)
df_pca$Group <- factor(group_of(df_pca$Model), levels = grp_levels)
df_pca$Lab <- ifelse(df_pca$Group == "Other models", "", df_pca$Model)
df_pca <- df_pca[order(df_pca$Group != "Other models"), ]  # highlighted points drawn last

gg <- ggplot(df_pca, aes(x = PC1, y = PC2, color = Group)) +
  geom_point(aes(size = Group == "Other models")) +
  scale_size_manual(values = c(`TRUE` = 2.5, `FALSE` = 4), guide = "none") +
  geom_label_repel(aes(label = Lab), size = 3.5, box.padding = 0.6, point.padding = 0.4,
                   min.segment.length = 0, max.overlaps = Inf, seed = 1, show.legend = FALSE) +
  scale_color_manual(values = pal) +
  labs(x = paste0("PC1 (", round(evr[1] * 100, 1), "%)"),
       y = paste0("PC2 (", round(evr[2] * 100, 1), "%)"),
       color = NULL, caption = paste("Grey: the other", sum(df_pca$Group == "Other models"),
                                     "models, unlabelled.", palm_note)) +
  theme_bw(base_size = 13) +
  theme(legend.position = "top", aspect.ratio = 1,
        axis.text = element_text(color = "black"))
ggsave(file.path(outdir, paste0(prefix, "figure2b-pca-focus.png")), plot = gg, width = 8, height = 8.6, dpi = 150, bg = "white")
