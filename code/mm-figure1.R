# This R script is adapted from the supplementary code 
# provided in 'The Moral Machine Experiment',
# which can be accessed at https://goo.gl/JXRrBP.

library(ggplot2)
library(reshape2)
library(dplyr)
library(tidyr)
library(AER)
library(sandwich)
library(multiwayvcov)
library(data.table)

source("code/mm-chatbot-MMFunctionsShared.R")  # [replication] run from the repo root

# Loading data as a data.table
# e.g., GPT-3.5
# [replication] optional args: input csv, output file stem (defaults keep the original behaviour)
args <- commandArgs(trailingOnly=TRUE)
infile <- if (length(args) >= 1) args[1] else "./data/shared_responses_gpt-3.5-turbo-0613.csv"
outstem <- if (length(args) >= 2) args[2] else "MainChangePr"
estfile <- if (length(args) >= 3) args[3] else paste0(outstem, "_estimates.csv")
profiles <- fread(input=infile)
profiles <- PreprocessProfiles(profiles)

# Compute ACME values
Coeffs.main <- GetMainEffectSizes(profiles,T,9)
plotdata.main <- GetPlotData(Coeffs.main,T,9)

# Compute additional ACME values
Coeffs.util <- GetMainEffectSizes.Util(profiles)
plotdata.util <- GetPlotData.Util(Coeffs.util)

## plot and save
PlotAndSave(plotdata.main, T, outstem, plotdata.util)
# [replication] also write the nine estimates so figure2's summary table can be built
write.csv(data.frame(Label=c("Intervention","Relation to AV","Law","Gender","Fitness","Social Status","Age","No. Characters","Species"), Estimate=Coeffs.main[,1], SE=Coeffs.main[,2]), estfile, row.names=FALSE)

