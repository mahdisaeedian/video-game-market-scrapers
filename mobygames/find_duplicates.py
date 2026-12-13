import pandas as pd

# Load Excel file
df = pd.read_csv("data/merged_game_data_5.csv")

# Ensure the first column is named 'number'
df.columns = df.columns.str.strip()  # Strip spaces from column names
if df.columns[0] != 'Number':
    df.rename(columns={df.columns[0]: 'Number'}, inplace=True)

# Store deleted rows here
deleted_rows = []

# Group by 'number'
grouped = df.groupby('Number')

# Keep rows that survive here
final_rows = []

# Process each group
for _, group in grouped:
    if len(group) == 1:
        final_rows.append(group.iloc[0])
    else:
        group = group.reset_index(drop=True)
        # Start with first row as candidate
        keeper = group.iloc[0]
        for i in range(1, len(group)):
            current = group.iloc[i]

            if keeper.equals(current):
                deleted_rows.append(current)
                continue

            # Count non-empty fields
            keeper_non_empty = keeper.astype(str).str.strip().replace('', pd.NA).count()
            current_non_empty = current.astype(str).str.strip().replace('', pd.NA).count()

            if current_non_empty == 0:
                deleted_rows.append(current)
            elif keeper_non_empty == 0:
                deleted_rows.append(keeper)
                keeper = current
            elif current_non_empty > keeper_non_empty:
                deleted_rows.append(keeper)
                keeper = current
            else:
                deleted_rows.append(current)

        final_rows.append(keeper)

# Create DataFrames
cleaned_df = pd.DataFrame(final_rows)
deleted_df = pd.DataFrame(deleted_rows)

# Save outputs
cleaned_df.to_excel("output/cleaned_output.xlsx", index=False)
deleted_df.to_excel("output/deleted_rows.xlsx", index=False)

print("Processing complete. Outputs saved as 'cleaned_output.xlsx' and 'deleted_rows.xlsx'")
