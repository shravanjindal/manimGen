# Data Directory

This directory contains datasets, processing scripts, and analysis tools for the Manim code generator project.

## Directory Structure

```
data/
├── final/                      # Clean, production-ready datasets
│   ├── final_manim_dataset.parquet       # SFT training data (2,229 examples)
│   └── final_manim_reasoning.parquet     # Reasoning training data (907 examples)
├── raw/                        # Raw and experimental datasets
│   ├── compiled_manim_dataset.parquet    # Intermediate compilation
│   ├── compiled_manim_dataset_extra.parquet  # Extended dataset
│   ├── teacher_generated_data.jsonl     # AI-generated examples
│   ├── teacher_generated_data_cleaned.jsonl  # Cleaned AI data
│   ├── teacher_model_prompts*.jsonl     # Generation prompts
│   └── repo_extracted_data/             # Repository-extracted examples
└── processing/                 # Data processing and analysis scripts
    ├── compile_datasets.py              # Dataset compilation
    ├── prepare_reasoning_dataset.py     # Reasoning data preparation
    ├── generate_teacher_data.py         # AI data generation
    ├── data_curation.py                 # Data cleaning utilities
    └── analysis/                        # Analysis scripts
        ├── analyze_sequence_length.py   # Length distribution analysis
        ├── analyze_original_bespoke_dataset_length.py
        └── analyze_teacher_data_length.py
```

## Final Datasets

### `final_manim_dataset.parquet`

**Purpose**: Training data for the base SFT model

**Format**:
```json
{
  "instruction": "Create a red circle that moves from left to right",
  "code": "from manim import *\n\nclass Example(Scene):...",
  "prompt": "### Instruction:\nCreate a red circle...",
  "source": "compiled",
  "category": "basic_shapes"
}
```

**Statistics**:
- **Examples**: 2,229
- **Average length**: 624 tokens
- **95th percentile**: 1,459 tokens
- **Sources**: Multiple compilation sources

### `final_manim_reasoning.parquet`

**Purpose**: Training data for reasoning-enhanced model

**Format**:
```json
{
  "instruction": "Create a bouncing ball animation",
  "reasoning": "1. Understanding the concept: Create a ball that bounces...",
  "code": "from manim import *\n\nclass BouncingBall(Scene):...",
  "prompt": "### Instruction:\nCreate a bouncing ball...",
  "source": "teacher_generated"
}
```

**Statistics**:
- **Examples**: 907
- **Average reasoning length**: ~200 words
- **Generation method**: Teacher model with reasoning prompts

## Raw Datasets

### Compiled Datasets

- **`compiled_manim_dataset.parquet`**: Initial compilation from multiple sources
- **`compiled_manim_dataset_extra.parquet`**: Extended version with additional sources

**Sources included**:
- Manim community examples
- Documentation samples
- User-contributed code
- Synthetic variations

### Teacher-Generated Data

- **`teacher_generated_data.jsonl`**: Raw AI-generated examples
- **`teacher_generated_data_cleaned.jsonl`**: Post-processed and validated examples

**Generation process**:
1. Create diverse instruction prompts
2. Generate reasoning traces with teacher model
3. Generate corresponding code
4. Validate and clean outputs

### Repository Extractions

- **`repo_docs_*.jsonl`**: Documentation examples
- **`repo_docstrings_*.jsonl`**: Function documentation
- **`repo_examples_*.jsonl`**: Code examples

## Data Processing Scripts

### Core Scripts

#### `compile_datasets.py`
Combines multiple data sources into unified datasets.

```bash
python data/processing/compile_datasets.py \
    --input_files data1.jsonl data2.jsonl \
    --output_file final_dataset.parquet \
    --min_code_length 50 \
    --max_code_length 2000
```

#### `prepare_reasoning_dataset.py`
Processes reasoning data for training.

```bash
python data/processing/prepare_reasoning_dataset.py \
    --input_file teacher_data.jsonl \
    --output_file reasoning_dataset.parquet \
    --validate_reasoning
```

#### `generate_teacher_data.py`
Generates new training examples using a teacher model.

```bash
python data/processing/generate_teacher_data.py \
    --model_id Qwen/Qwen2.5-Coder-7B-Instruct \
    --prompts_file instruction_prompts.jsonl \
    --output_file generated_data.jsonl \
    --num_examples 1000
```

### Analysis Scripts

#### `analyze_sequence_length.py`
Analyzes token length distribution in datasets.

```bash
python data/processing/analysis/analyze_sequence_length.py \
    --data_path final_dataset.parquet \
    --model_id Qwen/Qwen2.5-Coder-7B-Instruct \
    --save_plot sequence_analysis.png
```

**Output includes**:
- Mean, median, std deviation
- Percentile distributions (95th, 99th)
- Recommended max_seq_length values
- Visualization plots

## Data Quality Standards

### Code Quality
- **Syntax validation**: All code must parse correctly
- **Manim compatibility**: Uses valid Manim classes and methods
- **Functionality**: Code should produce meaningful animations
- **Style consistency**: Follows Python best practices

### Instruction Quality
- **Clarity**: Instructions should be unambiguous
- **Specificity**: Include relevant details (colors, positions, timing)
- **Diversity**: Cover various animation types and complexity levels
- **Completeness**: Instructions should be self-contained

### Reasoning Quality (for reasoning dataset)
- **Logical flow**: Step-by-step breakdown of the problem
- **Technical accuracy**: Correct understanding of Manim concepts
- **Completeness**: Covers all major aspects of the solution
- **Clarity**: Written in clear, understandable language

## Usage Guidelines

### For Training
1. Use `final/` datasets for actual training
2. Validate data quality before training
3. Consider sequence length distribution for max_seq_length setting
4. Monitor for overfitting on smaller datasets

### For Development
1. Use `raw/` data for experimentation
2. Process with appropriate scripts before use
3. Validate any new data additions
4. Document data sources and processing steps

### For Analysis
1. Use analysis scripts to understand data characteristics
2. Compare different dataset versions
3. Monitor data quality metrics
4. Identify potential improvement areas

## Data Pipeline

### Standard Processing Flow

1. **Collection**: Gather data from various sources
2. **Extraction**: Parse and extract relevant information
3. **Cleaning**: Remove duplicates, fix formatting issues
4. **Validation**: Check code syntax and instruction quality
5. **Compilation**: Combine sources into unified format
6. **Analysis**: Understand data characteristics
7. **Splitting**: Create train/validation splits if needed
8. **Finalization**: Save as parquet for efficient loading

### Quality Assurance

- **Automated checks**: Syntax validation, length checks
- **Manual review**: Sample validation for quality
- **Feedback loops**: Incorporate training results into data improvement
- **Version control**: Track dataset changes and improvements

## Adding New Data

### New Sources
1. Identify high-quality Manim code repositories
2. Extract examples with clear documentation
3. Process through compilation pipeline
4. Validate quality and add to appropriate dataset

### Synthetic Generation
1. Create diverse instruction prompts
2. Generate with teacher models
3. Validate outputs for correctness
4. Add successful examples to training data

### Community Contributions
1. Accept community-submitted examples
2. Validate code functionality
3. Ensure instruction clarity
4. Integrate into main datasets

## Best Practices

1. **Always validate new data** before adding to training sets
2. **Document data sources** for traceability
3. **Monitor data distribution** to avoid bias
4. **Regular quality audits** of existing data
5. **Version control** for all datasets
6. **Backup important datasets** before major changes 