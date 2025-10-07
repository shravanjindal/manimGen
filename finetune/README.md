# 🎬 Manim Animation Code Generator

A fine-tuned AI model for generating Manim animation code from natural language instructions. This project includes both standard SFT (Supervised Fine-Tuning) and reasoning-enhanced models that can generate Python code for creating mathematical animations.

## 🌟 Features

- **Two-stage training approach**: Basic SFT + Reasoning enhancement
- **Memory-optimized training**: Works on single GPU (P100 16GB) with QLoRA
- **Multiple inference interfaces**: CLI, Streamlit UI, Gradio web UI, and batch processing
- **Integrated rendering engine**: Direct rendering and testing of generated code
- **Iterative refinement**: Automatic error detection and code fixing
- **Comprehensive utilities**: Data processing, model management, and code validation
- **Ready-to-use models**: Pre-trained adapters for immediate use

## 📁 Repository Structure

```
finetune/
├── models/                          # Trained model adapters
│   ├── manim_sft_p100_adapter/     # Basic SFT adapter
│   └── manim_reasoning_sft_p100_adapter_v2/  # Reasoning-enhanced adapter
├── training/                        # Training scripts
│   ├── sft_training.py             # Single GPU SFT training
│   ├── reasoning_training.py       # Reasoning SFT training
│   ├── multi_gpu_training.py       # Multi-GPU FSDP training
│   └── fsdp_config.yaml           # FSDP configuration
├── inference/                       # Inference scripts and demos
│   ├── simple_inference.py        # Basic CLI inference
│   ├── batch_inference.py         # Batch processing
│   ├── gradio_demo.py             # Gradio web interface
│   └── examples/                   # Example scripts
├── streamlit_manim_generator.py     # Streamlit UI with rendering integration
├── data/                           # Datasets and processing
│   ├── final/                     # Clean, ready-to-use datasets
│   ├── raw/                       # Raw/intermediate data
│   └── processing/                # Data processing scripts
├── utils/                          # Utility modules
├── notebooks/                      # Development notebooks
├── docs/                          # Additional documentation
└── requirements.txt               # Python dependencies
```

## 🚀 Quick Start

### Installation

```bash
# Navigate to finetune directory
cd finetune

# Install dependencies
pip install -r requirements.txt

# Install Streamlit for the UI
pip install streamlit

# Optional: Install Manim for testing generated code
pip install manim
```

### Basic Usage

#### 1. Simple Code Generation

```bash
python inference/simple_inference.py \
    --adapter_path models/manim_sft_p100_adapter \
    --instruction "Create a red circle that moves from left to right"
```

#### 2. Streamlit Interface (Recommended)

```bash
streamlit run streamlit_manim_generator.py
```

Then open your browser to `http://localhost:8501`

Features:
- Interactive code generation with real-time preview
- Iterative refinement (up to 3 attempts on rendering failures)
- Both SFT and reasoning models support
- Integrated Manim rendering with video preview
- Download generated code and videos
- Error handling with automatic retry logic

#### 3. Gradio Web Interface

```bash
python inference/gradio_demo.py \
    --adapter_path models/manim_reasoning_sft_p100_adapter_v2
```

Then open your browser to `http://localhost:7860`

#### 4. Batch Processing

```bash
python inference/batch_inference.py \
    --adapter_path models/manim_sft_p100_adapter \
    --instructions_file examples/instructions.txt \
    --output_dir generated_code/
```

### Python API

```python
from inference.simple_inference import ManimCodeGenerator

# Initialize generator
generator = ManimCodeGenerator(
    base_model_id="Qwen/Qwen2.5-Coder-7B-Instruct",
    adapter_path="models/manim_reasoning_sft_p100_adapter_v2"
)

# Generate code
response = generator.generate_code(
    "Create a bouncing ball animation",
    reasoning_mode=True  # For reasoning models
)

# Extract clean code
code = generator.extract_python_code(response)
print(code)
```

## 🖥️ Streamlit Application

The Streamlit interface provides the most comprehensive experience for generating and testing Manim animations:

### Features

- **Model Selection**: Choose between SFT and reasoning models
- **Real-time Generation**: Interactive code generation with live feedback
- **Integrated Rendering**: Automatic code validation and video rendering
- **Iterative Refinement**: Up to 3 automatic attempts with error feedback
- **Video Preview**: Built-in video player for generated animations
- **Download Options**: Download both generated code and rendered videos
- **Example Instructions**: Built-in examples to get started quickly

### Usage

1. **Start the Application**:
   ```bash
   streamlit run streamlit_manim_generator.py
   ```

2. **Load Models**: Use the sidebar to select and load your preferred model

3. **Generate Animations**: 
   - Enter your instruction in the text area
   - Click "Generate Animation" 
   - The app will automatically generate code and attempt to render it
   - If rendering fails, it will automatically retry with error feedback

4. **Download Results**: Use the download buttons to save your code and videos

### Configuration

The Streamlit app automatically detects available models in the `models/` directory and provides configuration options for:
- Model selection (SFT vs Reasoning)
- Generation parameters (temperature, top-p, max tokens)
- Iteration limits for error handling

## 🔬 Models

### Basic SFT Model (`manim_sft_p100_adapter`)
- **Training**: Standard SFT on instruction-code pairs
- **Use case**: Direct code generation from instructions
- **Format**: `Instruction → Response`

### Reasoning Model (`manim_reasoning_sft_p100_adapter_v2`)
- **Training**: Two-stage (SFT + Reasoning enhancement)
- **Use case**: Step-by-step reasoning before code generation
- **Format**: `Instruction → Reasoning → Response`

## 🎯 Training Your Own Model

### 1. Prepare Data

```bash
# Process your dataset
python data/processing/compile_datasets.py \
    --input_files data1.jsonl data2.jsonl \
    --output_file data/final/my_dataset.parquet
```

### 2. Single GPU Training

```bash
# Basic SFT training
python training/sft_training.py \
    --data_path data/final/final_manim_dataset.parquet \
    --output_dir my_sft_model \
    --epochs 3

# Reasoning training (requires existing SFT adapter)
python training/reasoning_training.py \
    --data_path data/final/final_manim_reasoning.parquet \
    --adapter_path my_sft_model \
    --output_dir my_reasoning_model \
    --epochs 3
```

### 3. Multi-GPU Training

```bash
# Launch multi-GPU training
bash training/launch_fsdp_training.sh
```

## 📊 Datasets

### Final Datasets (Clean)
- `final_manim_dataset.parquet`: 2,229 instruction-code pairs for SFT
- `final_manim_reasoning.parquet`: 907 instruction-reasoning-code triplets

### Raw Datasets (Experimental)
- Various compiled datasets from different sources
- Teacher-generated data with reasoning traces
- Repository-extracted examples

## 🛠️ Development

### Running Tests

```bash
# Test inference
python inference/examples/basic_examples.py

# Test data processing
python data/processing/analyze_sequence_length.py
```

### Adding New Features

1. **New inference method**: Add to `inference/` directory
2. **Data processing**: Add to `data/processing/`
3. **Model utilities**: Add to `utils/`

## 📈 Performance

### Memory Requirements
- **Training**: 15GB+ VRAM (single P100/T4)
- **Inference**: 6-8GB VRAM
- **Multi-GPU**: 2x T4 (15GB each) with FSDP

### Training Time
- **SFT**: ~2-3 hours on P100
- **Reasoning**: ~1-2 hours on P100
- **Multi-GPU**: Faster with proper setup

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Add your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🔗 Links

- [Manim Documentation](https://docs.manim.community/)
- [Qwen2.5-Coder Model](https://huggingface.co/Qwen/Qwen2.5-Coder-7B-Instruct)
- [PEFT Documentation](https://huggingface.co/docs/peft/)

## 🔮 Future Work

This project provides a solid foundation for Manim code generation, but there are many exciting directions for future research and development:

### 🎯 **Advanced Training Methods**

#### **Direct Preference Optimization (DPO)**
- **Goal**: Align model outputs with human preferences without reward modeling
- **Approach**: Collect preference data comparing generated code quality
- **Benefits**: Better code quality, more intuitive animations, reduced hallucinations
- **Implementation**: Use TRL's DPOTrainer with curated preference datasets

#### **Reinforcement Learning from Verifier Rewards (RLVR)**
- **Goal**: Use automated verification to improve code correctness
- **Approach**: Train verifier models to check Manim code validity and visual quality
- **Benefits**: Higher success rate, fewer syntax errors, better visual outcomes
- **Implementation**: PPO training with rewards from code execution and visual analysis

#### **Constitutional AI for Code Generation**
- **Goal**: Self-improving models that critique and refine their own outputs
- **Approach**: Multi-step generation with self-correction mechanisms
- **Benefits**: More robust code, better error handling, improved edge cases

### 🧠 **Advanced Reasoning & Planning**

#### **Chain-of-Thought with Visual Planning**
- **Goal**: Enhanced reasoning that considers visual layout and animation flow
- **Approach**: Multi-modal reasoning combining text and visual understanding
- **Benefits**: Better spatial reasoning, improved animation timing, complex scene planning

#### **Tool-Augmented Generation**
- **Goal**: Models that can query Manim documentation and examples during generation
- **Approach**: RAG (Retrieval-Augmented Generation) with Manim knowledge base
- **Benefits**: Up-to-date API usage, better function selection, reduced hallucinations

#### **Hierarchical Code Generation**
- **Goal**: Generate code at multiple levels (scene structure → objects → animations)
- **Approach**: Multi-agent systems with specialized sub-models
- **Benefits**: Better code organization, modular generation, complex scene handling

### 🎨 **Multimodal Extensions**

#### **Vision-Language Models (VLMs)**
- **Goal**: Generate code from visual descriptions, sketches, or reference images
- **Approach**: Integrate visual encoders with code generation models
- **Benefits**: Intuitive visual-to-code translation, better user experience

#### **Video-to-Code Generation**
- **Goal**: Reverse-engineer Manim code from animation videos
- **Approach**: Video understanding models combined with code synthesis
- **Benefits**: Learning from existing animations, style transfer capabilities

#### **Interactive Code Generation**
- **Goal**: Real-time code modification based on visual feedback
- **Approach**: Closed-loop systems with visual rendering and iterative refinement
- **Benefits**: Interactive animation design, rapid prototyping

### 🔄 **Training Data & Methodology Improvements**

#### **Synthetic Data Generation**
- **Goal**: Massively scale training data with AI-generated examples
- **Approach**: Teacher-student models, data augmentation, style variations
- **Benefits**: Larger datasets, diverse styles, improved generalization

#### **Multi-Task Learning**
- **Goal**: Joint training on related tasks (documentation, debugging, optimization)
- **Approach**: Shared representations across multiple code-related tasks
- **Benefits**: Better code understanding, transfer learning effects

#### **Curriculum Learning**
- **Goal**: Progressive training from simple to complex animations
- **Approach**: Staged training with increasing difficulty levels
- **Benefits**: Better learning efficiency, improved complex scene handling

### 🛠️ **Engineering & Deployment**

#### **Model Compression & Optimization**
- **Goal**: Smaller, faster models for real-time applications
- **Approach**: Distillation, quantization, pruning techniques
- **Benefits**: Mobile deployment, edge computing, reduced inference costs

#### **Streaming Generation**
- **Goal**: Real-time code generation for interactive applications
- **Approach**: Streaming architectures, incremental generation
- **Benefits**: Live coding assistance, interactive tutorials

#### **Multi-Language Support**
- **Goal**: Generate code in multiple animation frameworks
- **Approach**: Framework-agnostic representations, cross-compilation
- **Benefits**: Broader applicability, framework migration tools

### 📊 **Evaluation & Quality Assurance**

#### **Automated Quality Metrics**
- **Goal**: Comprehensive evaluation beyond syntax correctness
- **Approach**: Visual quality assessment, animation smoothness metrics
- **Benefits**: Better model selection, objective quality measurement

#### **Human-in-the-Loop Evaluation**
- **Goal**: Systematic collection of human preferences and feedback
- **Approach**: Crowdsourced evaluation platforms, expert review systems
- **Benefits**: Better alignment with human expectations, preference datasets

#### **Benchmark Development**
- **Goal**: Standardized benchmarks for animation code generation
- **Approach**: Diverse test suites, difficulty grading, community challenges
- **Benefits**: Fair model comparison, research progress tracking

### 🌐 **Community & Ecosystem**

#### **Plugin System**
- **Goal**: Extensible architecture for community contributions
- **Approach**: Modular design, standardized interfaces
- **Benefits**: Community-driven improvements, specialized domains

#### **Educational Applications**
- **Goal**: AI-powered learning tools for Manim and animation concepts
- **Approach**: Tutoring systems, interactive lessons, personalized learning
- **Benefits**: Democratized animation education, improved learning outcomes

#### **Integration with Design Tools**
- **Goal**: Seamless integration with popular design and presentation software
- **Approach**: APIs, plugins, export formats
- **Benefits**: Designer-friendly workflows, broader adoption

### 🔬 **Research Directions**

#### **Interpretability & Explainability**
- **Goal**: Understanding how models generate animation concepts
- **Approach**: Attention visualization, concept probing, causal analysis
- **Benefits**: Better debugging, model improvement insights

#### **Few-Shot Learning**
- **Goal**: Quick adaptation to new animation styles or domains
- **Approach**: Meta-learning, prompt engineering, in-context learning
- **Benefits**: Rapid customization, domain adaptation

#### **Collaborative AI**
- **Goal**: Multi-agent systems for complex animation projects
- **Approach**: Specialized agents for different aspects (layout, timing, effects)
- **Benefits**: Handling complex projects, specialized expertise

### 🚀 **Getting Started with Future Work**

1. **Choose a direction** that aligns with your interests and resources
2. **Start small** with proof-of-concept implementations
3. **Leverage existing tools** like TRL for DPO, HuggingFace for models
4. **Build on this foundation** - the current repository provides a solid starting point
5. **Contribute back** to the community with your findings and implementations

## 🆘 Troubleshooting

### Common Issues

1. **CUDA OOM**: Reduce batch size or use gradient accumulation
2. **Model loading errors**: Check adapter path and model compatibility
3. **Slow inference**: Ensure proper quantization settings

### Getting Help

- Check the `docs/TROUBLESHOOTING.md` file
- Open an issue on GitHub
- Review the example scripts in `inference/examples/`

---

**Happy animating! 🎬✨** 