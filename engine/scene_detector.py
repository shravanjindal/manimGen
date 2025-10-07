"""
Scene Detection Module for Manim Code

This module provides functionality to automatically detect Scene classes
in Python code using Abstract Syntax Tree (AST) parsing. It finds all
classes that inherit from manim.Scene or its subclasses.
"""

import ast
import re
from typing import List, Dict, Optional, Tuple


class SceneDetector:
    """
    Detects Scene classes in Python code using AST parsing.
    
    This class can identify:
    - Direct Scene inheritance: class MyScene(Scene)
    - Qualified Scene inheritance: class MyScene(manim.Scene)
    - Nested Scene inheritance: class MyScene(SomeOtherScene)
    """
    
    def __init__(self):
        self.scene_classes = []
        self.imports = {}
        self.scene_base_names = {
            'Scene', 'MovingCameraScene', 'ThreeDScene', 'ZoomedScene',
            'LinearTransformationScene', 'VectorScene'
        }
    
    def detect_scenes(self, code: str) -> List[Dict[str, str]]:
        """
        Detect all Scene classes in the given Python code.
        
        Args:
            code (str): Python source code to analyze
            
        Returns:
            List[Dict[str, str]]: List of detected scenes with metadata
                Each dict contains:
                - 'name': The class name
                - 'line': Line number where class is defined
                - 'parent': Parent class name
                - 'qualified_parent': Fully qualified parent name if available
        """
        try:
            tree = ast.parse(code)
            self.scene_classes = []
            self.imports = {}
            
            # First pass: collect imports
            self._collect_imports(tree)
            
            # Second pass: find Scene classes
            self._find_scene_classes(tree)
            
            return self.scene_classes
            
        except SyntaxError as e:
            raise ValueError(f"Syntax error in provided code: {e}")
        except Exception as e:
            raise RuntimeError(f"Failed to parse code: {e}")
    
    def _collect_imports(self, node: ast.AST) -> None:
        """Collect all import statements to understand module aliases."""
        for child in ast.walk(node):
            if isinstance(child, ast.Import):
                for alias in child.names:
                    self.imports[alias.asname or alias.name] = alias.name
            elif isinstance(child, ast.ImportFrom):
                if child.module:
                    for alias in child.names:
                        imported_name = alias.asname or alias.name
                        full_name = f"{child.module}.{alias.name}" if alias.name != '*' else child.module
                        self.imports[imported_name] = full_name
    
    def _find_scene_classes(self, node: ast.AST) -> None:
        """Find all classes that inherit from Scene or Scene subclasses."""
        for child in ast.walk(node):
            if isinstance(child, ast.ClassDef):
                scene_info = self._check_if_scene_class(child)
                if scene_info:
                    self.scene_classes.append(scene_info)
    
    def _check_if_scene_class(self, class_node: ast.ClassDef) -> Optional[Dict[str, str]]:
        """
        Check if a class definition is a Scene class.
        
        Args:
            class_node: AST node representing a class definition
            
        Returns:
            Dict with scene information if it's a Scene class, None otherwise
        """
        for base in class_node.bases:
            parent_name = self._get_base_class_name(base)
            if self._is_scene_class(parent_name):
                return {
                    'name': class_node.name,
                    'line': class_node.lineno,
                    'parent': parent_name.split('.')[-1],  # Get just the class name
                    'qualified_parent': parent_name
                }
        return None
    
    def _get_base_class_name(self, base: ast.expr) -> str:
        """Extract the full name of a base class from an AST node."""
        if isinstance(base, ast.Name):
            # Simple name like 'Scene'
            base_name = base.id
            return self.imports.get(base_name, base_name)
        elif isinstance(base, ast.Attribute):
            # Qualified name like 'manim.Scene'
            return self._get_attribute_name(base)
        else:
            # Handle other complex cases
            return ast.unparse(base) if hasattr(ast, 'unparse') else str(base)
    
    def _get_attribute_name(self, attr_node: ast.Attribute) -> str:
        """Recursively build the full attribute name."""
        if isinstance(attr_node.value, ast.Name):
            module_name = attr_node.value.id
            resolved_module = self.imports.get(module_name, module_name)
            return f"{resolved_module}.{attr_node.attr}"
        elif isinstance(attr_node.value, ast.Attribute):
            parent_name = self._get_attribute_name(attr_node.value)
            return f"{parent_name}.{attr_node.attr}"
        else:
            return f"{ast.unparse(attr_node.value) if hasattr(ast, 'unparse') else str(attr_node.value)}.{attr_node.attr}"
    
    def _is_scene_class(self, class_name: str) -> bool:
        """
        Determine if a class name represents a Scene class.
        
        This method checks:
        1. Direct Scene class names
        2. Manim module qualified names
        3. Known Scene subclass patterns
        """
        # Remove module qualifiers for checking
        simple_name = class_name.split('.')[-1]
        
        # Check if it's a known Scene base class
        if simple_name in self.scene_base_names:
            return True
        
        # Check if it's from manim module
        if 'manim' in class_name.lower() and simple_name in self.scene_base_names:
            return True
        
        # Check for Scene pattern in the name (like CustomScene, MyScene, etc.)
        if 'scene' in simple_name.lower() and simple_name != 'scene':
            return True
        
        return False
    
    def get_scene_summary(self, code: str) -> str:
        """
        Get a human-readable summary of detected scenes.
        
        Args:
            code (str): Python source code to analyze
            
        Returns:
            str: Formatted summary of detected scenes
        """
        scenes = self.detect_scenes(code)
        
        if not scenes:
            return "No Scene classes detected in the provided code."
        
        summary = f"Detected {len(scenes)} Scene class(es):\n"
        for i, scene in enumerate(scenes, 1):
            summary += f"  {i}. {scene['name']} (line {scene['line']}) - inherits from {scene['parent']}\n"
        
        return summary.strip()


def detect_scenes_in_code(code: str) -> List[str]:
    """
    Convenience function to get just the scene names from code.
    
    Args:
        code (str): Python source code to analyze
        
    Returns:
        List[str]: List of scene class names
    """
    detector = SceneDetector()
    scenes = detector.detect_scenes(code)
    return [scene['name'] for scene in scenes]


def validate_scene_code(code: str) -> Tuple[bool, str, List[str]]:
    """
    Validate that the code contains valid Scene classes.
    
    Args:
        code (str): Python source code to validate
        
    Returns:
        Tuple[bool, str, List[str]]: 
            - Boolean indicating if validation passed
            - Error message or success message
            - List of detected scene names
    """
    try:
        detector = SceneDetector()
        scenes = detector.detect_scenes(code)
        scene_names = [scene['name'] for scene in scenes]
        
        if not scenes:
            return False, "No Scene classes found in the provided code", []
        
        # Check if code has required imports
        if 'manim' not in code and 'from manim' not in code:
            return False, "Code appears to be missing manim imports", scene_names
        
        return True, f"Found {len(scenes)} valid Scene class(es)", scene_names
        
    except ValueError as e:
        return False, f"Syntax error: {e}", []
    except Exception as e:
        return False, f"Validation error: {e}", []


if __name__ == "__main__":
    # Test the scene detector with sample code
    test_code = '''
from manim import *

class CreateCircle(Scene):
    def construct(self):
        circle = Circle()
        circle.set_fill(PINK, opacity=0.5)
        self.play(Create(circle))

class SquareToCircle(Scene):
    def construct(self):
        circle = Circle()
        circle.set_fill(PINK, opacity=0.5)
        square = Square()
        square.rotate(PI / 4)
        self.play(Create(square))
        self.play(Transform(square, circle))
        self.play(FadeOut(square))

class My3DScene(ThreeDScene):
    def construct(self):
        pass
'''
    
    detector = SceneDetector()
    print(detector.get_scene_summary(test_code))
    print()
    
    # Test validation
    is_valid, message, scene_names = validate_scene_code(test_code)
    print(f"Validation: {message}")
    print(f"Scenes: {scene_names}") 