import pandas as pd
import streamlit as st
from pathlib import Path

st.set_page_config(page_title="Manim Dataset Explorer", layout="wide")

DATA_PATHS = {
    "Core compiled (SFT phase)": Path("data/compiled_manim_dataset.parquet"),
    "Extra compiled": Path("data/compiled_manim_dataset_extra.parquet"),
    "Final curated": Path("data/final_manim_dataset.parquet"),
}

@st.cache_resource(show_spinner=False)
def load_dataset(path: Path) -> pd.DataFrame:
    return pd.read_parquet(path)

st.title("🎞️ Manim Dataset Explorer")

# Sidebar controls
st.sidebar.header("Dataset Selection")
chosen_sets = st.sidebar.multiselect(
    "Choose which dataset(s) to view", list(DATA_PATHS.keys()), default=list(DATA_PATHS.keys())
)

if not chosen_sets:
    st.warning("Select at least one dataset from the sidebar to begin.")
    st.stop()

# Concatenate selected datasets
frames = []
for name in chosen_sets:
    path = DATA_PATHS[name]
    if not path.exists():
        st.error(f"Dataset file not found: {path}")
        st.stop()
    df = load_dataset(path)
    df["_dataset"] = name
    frames.append(df)

df_all = pd.concat(frames, ignore_index=True)

st.sidebar.markdown(f"**Total rows:** {len(df_all):,}")

# Filtering
with st.sidebar.expander("Filters", expanded=False):
    srcs = sorted(df_all["source"].unique())
    chosen_sources = st.multiselect("Source repositories", srcs, default=srcs)
    search_text = st.text_input("Search instruction contains… (case-insensitive)")

filtered = df_all
if chosen_sources and len(chosen_sources) < len(srcs):
    filtered = filtered[filtered["source"].isin(chosen_sources)]
if search_text:
    filtered = filtered[filtered["instruction"].str.contains(search_text, case=False, na=False)]

st.subheader("Filtered Results")
st.markdown(f"Showing **{len(filtered):,}** rows")

# Pagination
PAGE_SIZE = 20
page = st.number_input("Page", min_value=1, max_value=max(1, (len(filtered) - 1) // PAGE_SIZE + 1), step=1)
start = (page - 1) * PAGE_SIZE
end = start + PAGE_SIZE

for idx, row in filtered.iloc[start:end].iterrows():
    with st.expander(f"{idx}: {row['instruction'][:120]}…"):
        st.markdown(f"**Source:** `{row['source']}` | **Dataset:** {row['_dataset']}")
        st.code(row["instruction"], language="markdown")
        st.code(row["code"], language="python")

st.caption("Scroll through pages to explore more. Use filters on the left.")

# --- Editing mode -----------------------------------------------------------
if len(chosen_sets) == 1:
    st.sidebar.header("Edit mode (single dataset)")
    enable_edit = st.sidebar.checkbox("Enable edit/add/delete on filtered rows")
    if enable_edit:
        st.warning(
            "You are editing data from the selected dataset. Changes will **overwrite** the original Parquet file when you click 'Save changes'."
        )
        editable_df = filtered.copy()
        # Add a deletion column
        editable_df["_delete"] = False
        edited = st.data_editor(
            editable_df,
            num_rows="dynamic",
            use_container_width=True,
            column_config={
                "_delete": st.column_config.CheckboxColumn(label="Delete?"),
            },
            hide_index=True,
            key="editor",
        )
        if st.button("Save changes to disk", type="primary"):
            # Apply delete flag then drop helper column
            edited = edited[edited["_delete"] == False].drop(columns=["_delete"])
            # Ensure source column is set properly for new rows
            edited["source"] = edited["source"].fillna(df_all["source"].iloc[0])
            ds_name = chosen_sets[0]
            path = DATA_PATHS[ds_name]
            try:
                edited.to_parquet(path, index=False)
                st.success(f"Changes saved to {path} ({len(edited):,} rows)")
            except Exception as e:
                st.error(f"Failed to save: {e}")
else:
    st.sidebar.info("Select a single dataset if you want to edit entries.") 