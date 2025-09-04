#!/usr/bin/env python3
"""Deterministic pseudo-random number generator for consistent artwork generation."""

import hashlib
import struct
from typing import List, Tuple, Union


class DeterministicRandom:
    """A deterministic PRNG seeded by commit data for consistent artwork generation."""
    
    def __init__(self, seed_data: Union[str, bytes]):
        """Initialize with seed data.
        
        Args:
            seed_data: String or bytes to use as seed (typically commit hash)
        """
        if isinstance(seed_data, str):
            seed_data = seed_data.encode('utf-8')
        
        # Create a 32-byte seed from input data
        self.seed = hashlib.sha256(seed_data).digest()
        self.state = list(struct.unpack('8I', self.seed))
        self.counter = 0
    
    def _next_uint32(self) -> int:
        """Generate next 32-bit unsigned integer using a simple LCG."""
        # Linear Congruential Generator constants (from Numerical Recipes)
        a = 1664525
        c = 1013904223
        m = 2**32
        
        # Use counter to ensure we don't repeat
        idx = self.counter % 8
        self.state[idx] = (a * self.state[idx] + c) % m
        self.counter += 1
        
        return self.state[idx]
    
    def random(self) -> float:
        """Generate a random float in [0, 1)."""
        return self._next_uint32() / (2**32)
    
    def randint(self, a: int, b: int) -> int:
        """Generate a random integer in [a, b] inclusive."""
        return a + int(self.random() * (b - a + 1))
    
    def uniform(self, a: float, b: float) -> float:
        """Generate a random float in [a, b)."""
        return a + self.random() * (b - a)
    
    def choice(self, seq: List) -> any:
        """Choose a random element from a sequence."""
        if not seq:
            raise ValueError("Cannot choose from empty sequence")
        return seq[self.randint(0, len(seq) - 1)]
    
    def shuffle(self, seq: List) -> List:
        """Return a shuffled copy of the sequence."""
        result = seq.copy()
        for i in range(len(result) - 1, 0, -1):
            j = self.randint(0, i)
            result[i], result[j] = result[j], result[i]
        return result
    
    def sample(self, seq: List, k: int) -> List:
        """Sample k elements from sequence without replacement."""
        if k > len(seq):
            raise ValueError("Sample size larger than population")
        
        shuffled = self.shuffle(seq)
        return shuffled[:k]
    
    def gaussian(self, mu: float = 0.0, sigma: float = 1.0) -> float:
        """Generate a random number from normal distribution using Box-Muller."""
        # Simple Box-Muller transform
        u1 = self.random()
        u2 = self.random()
        
        # Avoid log(0)
        u1 = max(u1, 1e-10)
        
        import math
        z0 = math.sqrt(-2 * math.log(u1)) * math.cos(2 * math.pi * u2)
        return mu + sigma * z0
    
    def bytes_to_floats(self, data: bytes, count: int) -> List[float]:
        """Convert bytes to normalized floats [0, 1).
        
        Args:
            data: Input bytes (e.g., from hash)
            count: Number of floats to generate
            
        Returns:
            List of floats in [0, 1)
        """
        floats = []
        for i in range(count):
            if i < len(data):
                # Use byte value directly
                floats.append(data[i] / 256.0)
            else:
                # Generate more using PRNG
                floats.append(self.random())
        return floats
    
    def bytes_to_angles(self, data: bytes, count: int) -> List[float]:
        """Convert bytes to angles in degrees [0, 360).
        
        Args:
            data: Input bytes
            count: Number of angles to generate
            
        Returns:
            List of angles in degrees
        """
        floats = self.bytes_to_floats(data, count)
        return [f * 360.0 for f in floats]
    
    def low_discrepancy_points(self, n: int, dimensions: int = 2) -> List[Tuple[float, ...]]:
        """Generate low-discrepancy point sequence (Halton-like).
        
        Args:
            n: Number of points
            dimensions: Number of dimensions per point
            
        Returns:
            List of n-dimensional points
        """
        points = []
        primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29]  # First 10 primes
        
        for i in range(n):
            point = []
            for d in range(dimensions):
                if d < len(primes):
                    base = primes[d]
                    # Van der Corput sequence with deterministic offset
                    offset = (self._next_uint32() % 1000) / 1000.0
                    val = self._van_der_corput(i + 1, base) + offset
                    point.append(val % 1.0)
                else:
                    point.append(self.random())
            points.append(tuple(point))
        
        return points
    
    def _van_der_corput(self, n: int, base: int) -> float:
        """Van der Corput sequence for low-discrepancy points."""
        result = 0.0
        f = 1.0 / base
        while n > 0:
            result += f * (n % base)
            n //= base
            f /= base
        return result


def create_composition_seed(commit_sha: str, author: str = "", date_str: str = "") -> bytes:
    """Create a deterministic seed for composition layout.
    
    Args:
        commit_sha: Commit SHA hash
        author: Author name (optional)
        date_str: Date string (optional)
        
    Returns:
        32-byte seed for composition
    """
    seed_string = f"{commit_sha}||{author}||{date_str}"
    return hashlib.sha256(seed_string.encode('utf-8')).digest()


def hash_to_bytes(hash_str: str) -> bytes:
    """Convert hex hash string to bytes.
    
    Args:
        hash_str: Hexadecimal hash string
        
    Returns:
        Raw bytes from hash
    """
    # Remove any whitespace and ensure even length
    hash_str = hash_str.strip()
    if len(hash_str) % 2 != 0:
        hash_str = '0' + hash_str
    
    try:
        return bytes.fromhex(hash_str)
    except ValueError:
        # Fallback: use SHA256 of the string
        return hashlib.sha256(hash_str.encode('utf-8')).digest()