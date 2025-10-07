import json
import re
from pathlib import Path
from typing import Dict, List, Any, Optional, Set
from collections import Counter
import ast
import astor

class ManimTrainingDataPreparator:
    def __init__(self, data_dir: str = "data"):
        self.data_dir = Path(data_dir)
        self.latest_files = {
            "examples": next(self.data_dir.glob("repo_examples_*.jsonl")),
            "docstrings": next(self.data_dir.glob("repo_docstrings_*.jsonl")),
            "docs": next(self.data_dir.glob("repo_docs_*.jsonl"))
        }
        
        # Common Manim imports and objects
        self.manim_imports = {
            'manim', 'Scene', 'ThreeDScene', 'MovingCameraScene',
            'Circle', 'Square', 'Rectangle', 'Line', 'Arrow',
            'Text', 'MathTex', 'Tex', 'VGroup', 'VMobject',
            'Dot', 'Triangle', 'Polygon', 'RegularPolygon',
            'Write', 'Create', 'FadeIn', 'FadeOut', 'Transform',
            'UP', 'DOWN', 'LEFT', 'RIGHT', 'ORIGIN',
            'BLUE', 'RED', 'GREEN', 'YELLOW', 'WHITE'
        }
        
        self.manim_objects = {
            'Circle', 'Square', 'Rectangle', 'Line', 'Arrow',
            'Text', 'MathTex', 'Tex', 'VGroup', 'VMobject',
            'Dot', 'Triangle', 'Polygon', 'RegularPolygon',
            'Brace', 'BraceLabel', 'BraceText', 'BraceBetweenPoints',
            'Arrow', 'CurvedArrow', 'DoubleArrow', 'ArcBetweenPoints'
        }
        
        self.animation_methods = {
            'play', 'add', 'remove', 'wait', 'clear',
            'Write', 'Create', 'FadeIn', 'FadeOut', 'Transform',
            'MoveToTarget', 'GrowFromCenter', 'GrowFromPoint',
            'ShrinkToCenter', 'ApplyMethod', 'ApplyComplexFunction'
        }
    
    def _read_jsonl(self, file_path: Path) -> List[Dict]:
        """Read a JSONL file and return list of dictionaries."""
        with open(file_path, 'r', encoding='utf-8') as f:
            return [json.loads(line) for line in f]
    
    def _clean_code(self, code: str) -> str:
        """Clean and normalize code."""
        # Remove leading/trailing whitespace
        code = code.strip()
        
        # Fix indentation
        lines = code.split('\n')
        if lines:
            # Find minimum indentation
            min_indent = float('inf')
            for line in lines:
                if line.strip():
                    indent = len(line) - len(line.lstrip())
                    min_indent = min(min_indent, indent)
            
            # Remove minimum indentation from all lines
            if min_indent < float('inf'):
                lines = [line[min_indent:] if line.strip() else line for line in lines]
        
        # Ensure proper indentation for the construct method
        if 'def construct(self):' in code:
            construct_lines = []
            in_construct = False
            for line in lines:
                if 'def construct(self):' in line:
                    in_construct = True
                    construct_lines.append(line)
                elif in_construct and line.strip():
                    construct_lines.append('    ' + line)
                else:
                    construct_lines.append(line)
            lines = construct_lines
        
        return '\n'.join(lines)
    
    def _extract_imports(self, tree: ast.AST) -> List[str]:
        """Extract imports from AST."""
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for name in node.names:
                    if name.name in self.manim_imports:
                        imports.append(f"import {name.name}")
            elif isinstance(node, ast.ImportFrom):
                if node.module == 'manim' or any(name.name in self.manim_imports for name in node.names):
                    names = [name.name for name in node.names if name.name in self.manim_imports]
                    if names:
                        imports.append(f"from {node.module} import {', '.join(names)}")
        
        # Add common imports if not present
        if not any('from manim import' in imp for imp in imports):
            imports.append('from manim import *')
        
        return imports
    
    def _extract_scene_classes(self, tree: ast.AST) -> List[str]:
        """Extract Scene class definitions from AST."""
        scene_classes = []
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                bases = [b.id for b in node.bases if isinstance(b, ast.Name)]
                if any(base in {'Scene', 'ThreeDScene', 'MovingCameraScene'} for base in bases):
                    scene_classes.append(node.name)
        
        # If no scene class found, create a default one
        if not scene_classes:
            scene_classes.append('MyScene')
        
        return scene_classes
    
    def _extract_animation_methods(self, tree: ast.AST) -> List[str]:
        """Extract animation method calls from AST."""
        methods = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Attribute):
                    if node.func.attr in self.animation_methods:
                        methods.append(node.func.attr)
                elif isinstance(node.func, ast.Name):
                    if node.func.id in self.animation_methods:
                        methods.append(node.func.id)
        return methods
    
    def _extract_object_types(self, tree: ast.AST) -> List[str]:
        """Extract Manim object types from AST."""
        objects = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    if node.func.id in self.manim_objects:
                        objects.append(node.func.id)
        return objects
    
    def _calculate_complexity(self, tree: ast.AST) -> int:
        """Calculate code complexity score."""
        complexity = 0
        for node in ast.walk(tree):
            # Count control flow statements
            if isinstance(node, (ast.If, ast.For, ast.While, ast.Try, ast.With)):
                complexity += 2
            # Count function calls
            elif isinstance(node, ast.Call):
                complexity += 1
            # Count class definitions
            elif isinstance(node, ast.ClassDef):
                complexity += 3
            # Count function definitions
            elif isinstance(node, ast.FunctionDef):
                complexity += 2
            # Count assignments
            elif isinstance(node, ast.Assign):
                complexity += 1
        return complexity
    
    def _analyze_code(self, code: str) -> Dict[str, Any]:
        """Analyze code to extract useful metadata."""
        try:
            tree = ast.parse(code)
            analysis = {
                "imports": self._extract_imports(tree),
                "scene_classes": self._extract_scene_classes(tree),
                "animation_methods": self._extract_animation_methods(tree),
                "object_types": self._extract_object_types(tree),
                "complexity_score": self._calculate_complexity(tree)
            }
            return analysis
        except:
            return {
                "imports": ['from manim import *'],
                "scene_classes": ['MyScene'],
                "animation_methods": [],
                "object_types": [],
                "complexity_score": 0
            }
    
    def _clean_instruction(self, text: str, item_type: str) -> str:
        """Clean and format instruction text."""
        # Remove markdown code blocks
        text = re.sub(r'```.*?```', '', text, flags=re.DOTALL)
        
        # Remove inline code
        text = re.sub(r'`.*?`', '', text)
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        
        # Format based on type
        if item_type == "example_scene":
            # Extract the main purpose from the description
            match = re.search(r'this scene (.*?)(?:\.|$)', text.lower())
            if match:
                text = f"Create a Manim scene that {match.group(1)}"
            else:
                # Try to extract from the code
                if 'MathTex' in text:
                    text = "Create a Manim scene that displays a mathematical expression."
                elif 'Text' in text:
                    text = "Create a Manim scene that displays text."
                else:
                    text = "Create a Manim scene that demonstrates the given functionality."
        elif item_type == "docstring_example":
            # Make the instruction more specific
            if "demonstrates" in text.lower():
                text = text.replace("demonstrates", "shows how to use")
            elif "example" in text.lower():
                text = text.replace("example", "demonstration")
        
        # Ensure proper sentence ending
        if not text.endswith('.'):
            text += '.'
        
        return text
    
    def _create_training_example(self, item: Dict) -> Dict:
        """Convert a data item into a training example."""
        # Clean the code
        code = self._clean_code(item["code"])
        
        # Analyze the code
        code_analysis = self._analyze_code(code)
        
        # Clean and format the instruction
        instruction = self._clean_instruction(item["content_text"], item["type"])
        
        # Create the training example
        return {
            "instruction": instruction,
            "code": code,
            "metadata": {
                "source_type": item["type"],
                "source_url": item["source_url"],
                "complexity_score": code_analysis["complexity_score"],
                "imports": code_analysis["imports"],
                "scene_classes": code_analysis["scene_classes"],
                "animation_methods": code_analysis["animation_methods"],
                "object_types": code_analysis["object_types"]
            }
        }
    
    def prepare_training_data(self) -> Dict[str, List[Dict]]:
        """Prepare all data for training."""
        training_data = {
            "examples": [],
            "docstrings": [],
            "docs": []
        }
        
        # Process each data source
        for source_type, file_path in self.latest_files.items():
            items = self._read_jsonl(file_path)
            for item in items:
                training_example = self._create_training_example(item)
                training_data[source_type].append(training_example)
        
        return training_data
    
    def analyze_data(self, training_data: Dict[str, List[Dict]]) -> Dict[str, Any]:
        """Analyze the prepared training data."""
        analysis = {
            "total_examples": sum(len(examples) for examples in training_data.values()),
            "examples_by_source": {k: len(v) for k, v in training_data.items()},
            "complexity_distribution": Counter(),
            "common_imports": Counter(),
            "common_animation_methods": Counter(),
            "common_object_types": Counter()
        }
        
        for source_type, examples in training_data.items():
            for example in examples:
                metadata = example["metadata"]
                analysis["complexity_distribution"][metadata["complexity_score"]] += 1
                analysis["common_imports"].update(metadata["imports"])
                analysis["common_animation_methods"].update(metadata["animation_methods"])
                analysis["common_object_types"].update(metadata["object_types"])
        
        return analysis
    
    def save_training_data(self, training_data: Dict[str, List[Dict]], output_dir: str = "training_data"):
        """Save the prepared training data."""
        output_dir = Path(output_dir)
        output_dir.mkdir(exist_ok=True)
        
        # Save combined data
        with open(output_dir / "manim_training_data.jsonl", 'w', encoding='utf-8') as f:
            for source_type, examples in training_data.items():
                for example in examples:
                    f.write(json.dumps(example) + '\n')
        
        # Save source-specific data
        for source_type, examples in training_data.items():
            with open(output_dir / f"manim_{source_type}_data.jsonl", 'w', encoding='utf-8') as f:
                for example in examples:
                    f.write(json.dumps(example) + '\n')
    
    def run(self):
        """Run the complete data preparation process."""
        print("Preparing training data...")
        training_data = self.prepare_training_data()
        
        print("\nAnalyzing data...")
        analysis = self.analyze_data(training_data)
        
        print("\nData Analysis Results:")
        print(f"Total examples: {analysis['total_examples']}")
        print("\nExamples by source:")
        for source, count in analysis["examples_by_source"].items():
            print(f"  {source}: {count}")
        
        print("\nTop 5 most common imports:")
        for import_stmt, count in analysis["common_imports"].most_common(5):
            print(f"  {import_stmt}: {count}")
        
        print("\nTop 5 most common animation methods:")
        for method, count in analysis["common_animation_methods"].most_common(5):
            print(f"  {method}: {count}")
        
        print("\nTop 5 most common object types:")
        for obj_type, count in analysis["common_object_types"].most_common(5):
            print(f"  {obj_type}: {count}")
        
        print("\nSaving training data...")
        self.save_training_data(training_data)
        print("Done! Training data saved to training_data/ directory.")

if __name__ == "__main__":
    preparator = ManimTrainingDataPreparator()
    preparator.run() 