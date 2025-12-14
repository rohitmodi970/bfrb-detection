import requests
import argparse
import json
import os
import sys
from pathlib import Path
from typing import Optional, Dict
import time


class APITester:
    """Test client for Hand Gesture Video Rendering API."""
    
    def __init__(self, base_url: str = "http://localhost:5000"):
        self.base_url = base_url.rstrip('/')
        self.session = requests.Session()
    
    def test_health(self) -> Dict:
        """Test the health check endpoint."""
        print("=" * 60)
        print("Testing Health Check Endpoint")
        print("=" * 60)
        
        try:
            response = self.session.get(f"{self.base_url}/health", timeout=10)
            response.raise_for_status()
            
            data = response.json()
            print(f"✓ Status: {response.status_code}")
            print(f"✓ Server Status: {data.get('status')}")
            print(f"✓ FFmpeg Available: {data.get('ffmpeg_available')}")
            print()
            return data
            
        except requests.exceptions.RequestException as e:
            print(f"✗ Error: {e}")
            print()
            return {}
    
    def test_sequences(
        self,
        csv_file: str,
        subject: Optional[str] = None,
        gesture: Optional[str] = None,
        behavior: Optional[str] = None,
        phase: Optional[str] = None,
        orientation: Optional[str] = None
    ) -> Dict:
        """Test the sequences endpoint."""
        print("=" * 60)
        print("Testing Sequences Endpoint")
        print("=" * 60)
        
        if not os.path.exists(csv_file):
            print(f"✗ Error: CSV file not found: {csv_file}")
            print()
            return {}
        
        # Prepare files and data
        files = {'file': open(csv_file, 'rb')}
        data = {}
        
        if subject:
            data['subject'] = subject
        if gesture:
            data['gesture'] = gesture
        if behavior:
            data['behavior'] = behavior
        if phase:
            data['phase'] = phase
        if orientation:
            data['orientation'] = orientation
        
        print(f"CSV File: {csv_file}")
        print(f"File Size: {os.path.getsize(csv_file) / (1024*1024):.2f} MB")
        if data:
            print(f"Filters: {json.dumps(data, indent=2)}")
        print()
        
        try:
            print("Sending request...")
            start_time = time.time()
            
            response = self.session.post(
                f"{self.base_url}/sequences",
                files=files,
                data=data,
                timeout=300
            )
            
            elapsed = time.time() - start_time
            response.raise_for_status()
            
            result = response.json()
            
            print(f"✓ Status: {response.status_code}")
            print(f"✓ Response Time: {elapsed:.2f}s")
            print(f"✓ Total Sequences: {result.get('total_sequences', 0)}")
            print()
            
            # Display sequences
            sequences = result.get('sequences', [])
            if sequences:
                print("Available Sequences:")
                print("-" * 60)
                for i, seq in enumerate(sequences):
                    print(f"\nSequence {i}:")
                    print(f"  ID: {seq.get('sequence_id')}")
                    print(f"  Subject: {seq.get('subject')}")
                    print(f"  Gesture: {seq.get('gesture')}")
                    print(f"  Behavior: {seq.get('behavior')}")
                    print(f"  Orientation: {seq.get('orientation')}")
                    print(f"  Phase: {seq.get('phase')}")
                    print(f"  Frames: {seq.get('frame_count')}")
            
            print()
            return result
            
        except requests.exceptions.RequestException as e:
            print(f"✗ Error: {e}")
            if hasattr(e.response, 'text'):
                print(f"Response: {e.response.text}")
            print()
            return {}
        finally:
            files['file'].close()
    
    def test_render(
        self,
        csv_file: str,
        output_file: str,
        subject: Optional[str] = None,
        gesture: Optional[str] = None,
        behavior: Optional[str] = None,
        phase: Optional[str] = None,
        orientation: Optional[str] = None,
        framerate: int = 10,
        sequence_index: int = 0,
        use_cache: bool = True
    ) -> bool:
        """Test the render endpoint."""
        print("=" * 60)
        print("Testing Render Endpoint")
        print("=" * 60)
        
        if not os.path.exists(csv_file):
            print(f"✗ Error: CSV file not found: {csv_file}")
            print()
            return False
        
        # Prepare files and data
        files = {'file': open(csv_file, 'rb')}
        data = {
            'framerate': str(framerate),
            'sequence_index': str(sequence_index),
            'use_cache': 'true' if use_cache else 'false'
        }
        
        if subject:
            data['subject'] = subject
        if gesture:
            data['gesture'] = gesture
        if behavior:
            data['behavior'] = behavior
        if phase:
            data['phase'] = phase
        if orientation:
            data['orientation'] = orientation
        
        print(f"CSV File: {csv_file}")
        print(f"File Size: {os.path.getsize(csv_file) / (1024*1024):.2f} MB")
        print(f"Output File: {output_file}")
        print(f"Parameters:")
        print(json.dumps(data, indent=2))
        print()
        
        try:
            print("Sending request (this may take several minutes)...")
            start_time = time.time()
            
            response = self.session.post(
                f"{self.base_url}/render",
                files=files,
                data=data,
                timeout=1800,  # 30 minutes timeout
                stream=True
            )
            
            response.raise_for_status()
            
            # Save video file
            os.makedirs(os.path.dirname(os.path.abspath(output_file)), exist_ok=True)
            
            print("Downloading video...")
            with open(output_file, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
            
            elapsed = time.time() - start_time
            file_size = os.path.getsize(output_file)
            
            print(f"✓ Status: {response.status_code}")
            print(f"✓ Total Time: {elapsed:.2f}s ({elapsed/60:.2f} minutes)")
            print(f"✓ Video Size: {file_size / (1024*1024):.2f} MB")
            print(f"✓ Video saved to: {output_file}")
            print()
            
            return True
            
        except requests.exceptions.RequestException as e:
            print(f"✗ Error: {e}")
            if hasattr(e, 'response') and e.response is not None:
                try:
                    error_data = e.response.json()
                    print(f"Error Details: {json.dumps(error_data, indent=2)}")
                except:
                    print(f"Response: {e.response.text}")
            print()
            return False
        finally:
            files['file'].close()
    
    def run_full_test(
        self,
        csv_file: str,
        output_file: str,
        **kwargs
    ):
        """Run all tests in sequence."""
        print("\n")
        print("*" * 60)
        print("HAND GESTURE VIDEO API - FULL TEST SUITE")
        print("*" * 60)
        print()
        
        # Test 1: Health Check
        health_result = self.test_health()
        if not health_result.get('status') == 'healthy':
            print("⚠ Server is not healthy. Aborting tests.")
            return
        
        if not health_result.get('ffmpeg_available'):
            print("⚠ FFmpeg is not available. Video rendering will fail.")
        
        # Test 2: Get Sequences
        sequences_result = self.test_sequences(csv_file, **kwargs)
        if not sequences_result:
            print("⚠ Failed to retrieve sequences. Aborting render test.")
            return
        
        # Test 3: Render Video
        render_success = self.test_render(csv_file, output_file, **kwargs)
        
        # Summary
        print("=" * 60)
        print("TEST SUMMARY")
        print("=" * 60)
        print(f"✓ Health Check: {'PASSED' if health_result else 'FAILED'}")
        print(f"✓ Sequences: {'PASSED' if sequences_result else 'FAILED'}")
        print(f"✓ Render: {'PASSED' if render_success else 'FAILED'}")
        print()


def main():
    parser = argparse.ArgumentParser(
        description="Test client for Hand Gesture Video Rendering API",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Test health endpoint
  python api_tester.py --base-url http://localhost:5000 --test health
  
  # Get available sequences
  python api_tester.py --csv train.csv --test sequences
  
  # Render video with filters
  python api_tester.py --csv train.csv --output video.mp4 --test render \\
    --subject SUBJ_032761 --gesture "Wave hello"
  
  # Run full test suite
  python api_tester.py --csv train.csv --output video.mp4 --test full \\
    --subject SUBJ_032761 --gesture "Wave hello"
        """
    )
    
    parser.add_argument(
        '--base-url',
        default='http://localhost:5000',
        help='Base URL of the API server (default: http://localhost:5000)'
    )
    
    parser.add_argument(
        '--test',
        choices=['health', 'sequences', 'render', 'full'],
        default='full',
        help='Test to run (default: full)'
    )
    
    parser.add_argument(
        '--csv',
        help='Path to CSV file'
    )
    
    parser.add_argument(
        '--output',
        help='Output video file path'
    )
    
    # Filters
    parser.add_argument('--subject', help='Subject ID filter')
    parser.add_argument('--gesture', help='Gesture filter')
    parser.add_argument('--behavior', help='Behavior filter')
    parser.add_argument('--phase', help='Phase filter')
    parser.add_argument('--orientation', help='Orientation filter')
    
    # Render options
    parser.add_argument(
        '--framerate',
        type=int,
        default=10,
        help='Video framerate (default: 10)'
    )
    parser.add_argument(
        '--sequence-index',
        type=int,
        default=0,
        help='Sequence index to render (default: 0)'
    )
    parser.add_argument(
        '--no-cache',
        action='store_true',
        help='Disable parquet caching'
    )
    
    args = parser.parse_args()
    
    # Create tester
    tester = APITester(args.base_url)
    
    # Prepare kwargs
    kwargs = {
        'subject': args.subject,
        'gesture': args.gesture,
        'behavior': args.behavior,
        'phase': args.phase,
        'orientation': args.orientation,
        'framerate': args.framerate,
        'sequence_index': args.sequence_index,
        'use_cache': not args.no_cache
    }
    
    # Run tests
    if args.test == 'health':
        tester.test_health()
    
    elif args.test == 'sequences':
        if not args.csv:
            print("Error: --csv is required for sequences test")
            sys.exit(1)
        tester.test_sequences(args.csv, **kwargs)
    
    elif args.test == 'render':
        if not args.csv:
            print("Error: --csv is required for render test")
            sys.exit(1)
        if not args.output:
            print("Error: --output is required for render test")
            sys.exit(1)
        tester.test_render(args.csv, args.output, **kwargs)
    
    elif args.test == 'full':
        if not args.csv:
            print("Error: --csv is required for full test")
            sys.exit(1)
        if not args.output:
            args.output = 'test_output.mp4'
        tester.run_full_test(args.csv, args.output, **kwargs)


if __name__ == '__main__':
    main()