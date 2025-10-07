import os
import re
import json
import hashlib
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional

class ManimDataExtractor:
    def __init__(self, repo_dir: str = "manim", output_dir: str = "data"):
        """Initialize the extractor with repository and output directories."""
        self.repo_dir = Path(repo_dir)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Get the commit hash from the existing repo
        import subprocess
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=self.repo_dir,
            capture_output=True,
            text=True,
            check=True
        )
        self.commit_hash = result.stdout.strip()[:7]
        print(f"Using repository at commit {self.commit_hash}")

    def _generate_hash(self, content: str) -> str:
        """Generate a unique hash for content."""
        return hashlib.md5(content.encode()).hexdigest()

    def extract_example_files(self) -> str:
        """Extract code from example files."""
        output_filename = self.output_dir / f"repo_examples_{self.commit_hash}_{self.timestamp}.jsonl"
        
        example_dir = self.repo_dir / "example_scenes"
        if not example_dir.exists():
            print(f"Warning: {example_dir} does not exist")
            return output_filename

        print(f"Processing examples in {example_dir}...")
        with open(output_filename, 'w', encoding='utf-8') as output_file:
            for py_file in example_dir.glob('*.py'):
                try:
                    with open(py_file, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    # Extract module docstring as description
                    module_doc = re.search(r'"""(.*?)"""', content, re.DOTALL)
                    description = module_doc.group(1).strip() if module_doc else ""
                    
                    # Extract all Scene classes
                    scene_pattern = r'class\s+(\w+)\s*\(\s*Scene\s*\):.*?def\s+construct\s*\(.*?\):(.*?)(?=class\s+\w+\s*\(|$)'
                    scenes = re.finditer(scene_pattern, content, re.DOTALL)
                    
                    for scene_match in scenes:
                        scene_name = scene_match.group(1)
                        scene_code = scene_match.group(2)
                        
                        # Clean up the code
                        scene_code = re.sub(r'^\s{4}', '', scene_code, flags=re.MULTILINE)
                        
                        # Save the example
                        example_record = {
                            "id": self._generate_hash(scene_code),
                            "source_url": f"github://ManimCommunity/manim/example_scenes/{py_file.name}",
                            "type": "example_scene",
                            "title": scene_name,
                            "content_text": description,
                            "code": scene_code
                        }
                        output_file.write(json.dumps(example_record) + '\n')
                
                except Exception as e:
                    print(f"Error processing {py_file}: {e}")
        
        print(f"Example extraction complete. Data saved to {output_filename}")
        return output_filename

    def extract_docstrings(self) -> str:
        """Extract code examples from docstrings."""
        output_filename = self.output_dir / f"repo_docstrings_{self.commit_hash}_{self.timestamp}.jsonl"
        
        manim_dir = self.repo_dir / "manim"
        if not manim_dir.exists():
            print(f"Warning: {manim_dir} does not exist")
            return output_filename
        
        print(f"Processing docstrings in {manim_dir}...")
        py_files = list(manim_dir.glob('**/*.py'))
        print(f"Found {len(py_files)} Python files to process")
        
        with open(output_filename, 'w', encoding='utf-8') as output_file:
            for py_file in py_files:
                try:
                    with open(py_file, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    # Extract module/class/function name as title
                    rel_path = py_file.relative_to(self.repo_dir)
                    module_path = str(rel_path).replace('/', '.').replace('.py', '')
                    
                    # Find all docstrings with code examples
                    docstring_pattern = r'"""(.*?)"""'
                    docstrings = re.finditer(docstring_pattern, content, re.DOTALL)
                    
                    for ds_match in docstrings:
                        docstring = ds_match.group(1)
                        
                        # Look for code examples in the docstring
                        example_patterns = [
                            r'(?:Examples?:.*?\n)((?:\s{4}.*\n)+)',  # Standard indented example
                            r'(?:Examples?:.*?\n)(?:.*\n)*?```python\n(.*?)```',  # Markdown code block
                            r'((?:\s{4}from manim import.*\n)(?:\s{4}.*\n)+)',  # Any indented code block with manim import
                            r'((?:\s{4}class\s+\w+\s*\(\s*Scene\s*\).*\n)(?:\s{4}.*\n)+)',  # Any indented code block defining a Scene
                        ]
                        
                        for pattern in example_patterns:
                            examples = re.finditer(pattern, docstring, re.DOTALL)
                            
                            for ex_match in examples:
                                example_code = ex_match.group(1)
                                
                                # Skip if this doesn't look like Manim code
                                manim_indicators = [
                                    'manim import', 'Scene', 'self.play', 'self.add',
                                    'Circle(', 'Square(', 'Rectangle(', 'Triangle(', 
                                    'Dot(', 'Line(', 'Arrow(', 'Text(', 'MathTex(',
                                    'Create(', 'FadeIn(', 'Transform(', 'Animation'
                                ]
                                
                                if not any(indicator in example_code for indicator in manim_indicators):
                                    continue
                                
                                # Clean up the code
                                example_code = re.sub(r'^\s{4}', '', example_code, flags=re.MULTILINE)
                                
                                # Skip very short code snippets
                                if len(example_code.strip().split('\n')) < 3:
                                    continue
                                
                                # Extract context from the docstring
                                start_pos = ex_match.start()
                                context = docstring[:start_pos].strip()
                                
                                # Save the example
                                example_record = {
                                    "id": self._generate_hash(example_code),
                                    "source_url": f"github://ManimCommunity/manim/{rel_path}",
                                    "type": "docstring_example",
                                    "title": module_path,
                                    "content_text": context,
                                    "code": example_code
                                }
                                output_file.write(json.dumps(example_record) + '\n')
                
                except Exception as e:
                    print(f"Error processing {py_file}: {e}")
        
        print(f"Docstring extraction complete. Data saved to {output_filename}")
        return output_filename

    def extract_documentation(self) -> str:
        """Extract documentation content from RST files."""
        output_filename = self.output_dir / f"repo_docs_{self.commit_hash}_{self.timestamp}.jsonl"
        
        docs_dir = self.repo_dir / "docs" / "source"
        if not docs_dir.exists():
            print(f"Warning: {docs_dir} does not exist")
            return output_filename
        
        print(f"Processing documentation in {docs_dir}...")
        with open(output_filename, 'w', encoding='utf-8') as output_file:
            for rst_file in docs_dir.glob('**/*.rst'):
                try:
                    with open(rst_file, 'r', encoding='utf-8') as f:
                        content = f.read()
                    
                    # Extract sections and their content
                    section_pattern = r'([A-Za-z][^\n]*)\n[-=]+\n(.*?)(?=\n[A-Za-z][^\n]*\n[-=]+\n|\Z)'
                    sections = re.finditer(section_pattern, content, re.DOTALL)
                    
                    for section_match in sections:
                        section_title = section_match.group(1).strip()
                        section_content = section_match.group(2).strip()
                        
                        # Extract code blocks
                        code_pattern = r'\.\.\s+code-block::\s*python\n\n(.*?)(?=\n\n|\Z)'
                        code_blocks = re.finditer(code_pattern, section_content, re.DOTALL)
                        
                        for code_match in code_blocks:
                            code = code_match.group(1)
                            
                            # Skip if this doesn't look like Manim code
                            if not ('manim' in code.lower() or 'Scene' in code):
                                continue
                            
                            # Clean up the code
                            code = re.sub(r'^\s{4}', '', code, flags=re.MULTILINE)
                            
                            # Save the documentation section
                            doc_record = {
                                "id": self._generate_hash(section_content),
                                "source_url": f"github://ManimCommunity/manim/docs/source/{rst_file.relative_to(docs_dir)}",
                                "type": "documentation",
                                "title": section_title,
                                "content_text": section_content,
                                "code": code if code else None
                            }
                            output_file.write(json.dumps(doc_record) + '\n')
                
                except Exception as e:
                    print(f"Error processing {rst_file}: {e}")
        
        print(f"Documentation extraction complete. Data saved to {output_filename}")
        return output_filename

    def run(self):
        """Run the complete extraction process."""
        # Extract example files
        example_file = self.extract_example_files()
        
        # Extract docstring examples
        docstring_file = self.extract_docstrings()
        
        # Extract documentation
        docs_file = self.extract_documentation()
        
        print(f"Extraction successful!")
        print(f"Example files: {example_file}")
        print(f"Docstring examples: {docstring_file}")
        print(f"Documentation: {docs_file}")

if __name__ == "__main__":
    extractor = ManimDataExtractor()
    extractor.run() 