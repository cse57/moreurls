#!/usr/bin/python3

import os
import subprocess
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
import sys
import signal
import tempfile
import re
import time
from pathlib import Path
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(message)s',
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger('reconx')

class ScriptRunner:
    def __init__(self):
        self.running_processes = []
        self.cli_results = set()
        self.output_mode = False  # Flag for output file mode
        self.lock = threading.Lock()  # Thread safety for shared resources
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)

    def list_scripts(self, directory):
        """List all .sh files in the given directory with full path."""
        directory = os.path.expanduser(directory)
        if not os.path.exists(directory):
            raise FileNotFoundError(f"Directory not found: {directory}")
        
        scripts = [f for f in os.listdir(directory) if f.endswith('.sh')]
        return sorted(scripts)  # Sort scripts for consistent execution order

    def print_output(self, process, script_name, domain, silent):
        """Handle process stdout with proper encoding and error handling."""
        colors = {
            'green': "\033[32m",
            'cyan': "\033[36m",
            'white': "\033[37m",
            'reset': "\033[0m"
        }
        
        module_name = script_name.rsplit('.', 1)[0]
        
        try:
            # FIX: show the running banner once before reading lines, so the
            # first real output line is never silently dropped.
            if self.output_mode and not hasattr(self, 'cli_mode'):
                logger.info(f"{colors['cyan']}[+] Running {module_name} scan on [{domain}]{colors['reset']}")

            for line in iter(process.stdout.readline, ''):
                if not line:
                    break
                if not silent and not hasattr(self, 'cli_mode'):
                    # Show every output line when not in silent mode
                    logger.info(f"{colors['green']}[{module_name}]{colors['reset']} "
                        f"{colors['white']}{line.strip()}{colors['reset']}")
        except Exception as e:
            if not hasattr(self, 'cli_mode'):
                logger.error(f"Error reading output from {script_name}: {str(e)}")

    def print_error(self, process, script_name):
        """Handle process stderr with proper encoding and error handling."""
        red = "\033[31m"
        reset = "\033[0m"
        module_name = script_name.rsplit('.', 1)[0]
        
        try:
            for line in iter(process.stderr.readline, ''):
                if not line:
                    break
                if not hasattr(self, 'cli_mode'):
                    logger.error(f"{red}[{module_name}] ERROR: {line.strip()}{reset}")
        except Exception as e:
            if not hasattr(self, 'cli_mode'):
                logger.error(f"Error reading stderr from {script_name}: {str(e)}")

    def run_script(self, script, domain, temp_dir, silent, timeout=None):
        """Run a single script with improved error handling and output management."""
        script_path = os.path.join(os.path.expanduser("~/tools/reconX/tools/moreurls/modules"), script)
        if not os.path.exists(script_path):
            if not hasattr(self, 'cli_mode'):
                logger.error(f"Script not found: {script_path}")
            return 1

        script_output_dir = os.path.join(temp_dir, script.rsplit('.', 1)[0])
        os.makedirs(script_output_dir, exist_ok=True)

        try:
            process = subprocess.Popen(
                f"bash {script_path} {domain} {script_output_dir}",
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding='utf-8',
                errors='replace',
                preexec_fn=os.setsid
            )
            
            with self.lock:
                self.running_processes.append(process)
            
            stdout_thread = threading.Thread(target=self.print_output, args=(process, script, domain, silent))
            stderr_thread = threading.Thread(target=self.print_error, args=(process, script))
            
            stdout_thread.daemon = True  # Ensure threads don't block program exit
            stderr_thread.daemon = True
            
            stdout_thread.start()
            stderr_thread.start()

            try:
                exit_code = process.wait(timeout=timeout if timeout else None)
            except subprocess.TimeoutExpired:
                if not hasattr(self, 'cli_mode'):
                    logger.warning(f"[!] {script.rsplit('.', 1)[0]} script timed out after "
                          f"{timeout} seconds.")
                try:
                    os.killpg(os.getpgid(process.pid), signal.SIGTERM)
                except (ProcessLookupError, OSError):
                    pass
                exit_code = -1
            
            # FIX: join with 5 s instead of 1 s so long-running tools (katana,
            # crawlergo) fully flush their stdout/stderr before we move on.
            stdout_thread.join(5)
            stderr_thread.join(5)
            
            with self.lock:
                if process in self.running_processes:
                    self.running_processes.remove(process)
            
            return exit_code
            
        except Exception as e:
            if not hasattr(self, 'cli_mode'):
                logger.error(f"Error running script {script}: {str(e)}")
            return 1

    def consolidate_output(self, temp_dir, output_file, cli_mode=False):
        """Consolidate output with optional CLI display."""
        unique_lines = set()
        url_pattern = re.compile(r'https?://[^\s<>"\']+|www\.[^\s<>"\']+')

        try:
            for root, _, files in os.walk(temp_dir):
                for file in files:
                    file_path = os.path.join(root, file)
                    try:
                        with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                            for line in f:
                                line = line.strip()
                                # FIX: removed the blanket '[...]' line filter that
                                # was discarding all gospider output.  URL-pattern
                                # matching below is sufficient to extract only URLs.
                                matches = url_pattern.findall(line)
                                for match in matches:
                                    url = match.strip().rstrip('\\')
                                    # Add www. prefix if the URL starts with a domain
                                    if url.startswith('www.'):
                                        url = 'http://' + url
                                    unique_lines.add(url)
                    except Exception as e:
                        if not hasattr(self, 'cli_mode'):
                            logger.error(f"Error processing file {file_path}: {str(e)}")

            # Update CLI results if in CLI mode
            if cli_mode:
                with self.lock:
                    self.cli_results.update(unique_lines)

            # Write to file if output_file is provided
            if output_file:
                output_path = Path(output_file)
                output_path.parent.mkdir(parents=True, exist_ok=True)
                
                # FIX: deduplicate against already-written content so that
                # running multiple domains in list mode does not produce
                # duplicate URLs in the output file.
                existing = set()
                if output_path.exists():
                    try:
                        with open(output_file, 'r', encoding='utf-8') as ef:
                            for el in ef:
                                existing.add(el.strip())
                    except Exception:
                        pass
                new_urls = unique_lines - existing

                if new_urls:
                    with open(output_file, 'a', encoding='utf-8') as f:
                        for url in sorted(new_urls):
                            f.write(url + '\n')
                        f.flush()
                        os.fsync(f.fileno())

                if not cli_mode and not hasattr(self, 'silent_mode') and new_urls:
                    logger.info(f"[+] Added {len(new_urls)} unique URLs to {output_file}")

        except Exception as e:
            if not hasattr(self, 'cli_mode'):
                logger.error(f"Error consolidating output: {str(e)}")

    def display_cli_results(self):
        """Display consolidated results in the terminal."""
        if self.cli_results:
            for url in sorted(self.cli_results):
                print(url)
            # If you want to show total count, uncomment below
            # print(f"Total unique URLs found: {len(self.cli_results)}")
        else:
            if not hasattr(self, 'silent_mode'):
                logger.warning("No URLs were found.")

    def signal_handler(self, signum, frame):
        """Handle interrupt signals cleanly."""
        logger.warning("\nInterrupt received! Stopping all processes...")
        with self.lock:
            for process in self.running_processes:
                try:
                    os.killpg(os.getpgid(process.pid), signal.SIGTERM)
                except (ProcessLookupError, OSError):
                    pass
        logger.warning("All processes stopped. Exiting.")
        sys.exit(1)

def process_domain(domain, runner, output_file, concurrency, silent, timeout, cli_mode, temp_dir):
    """Process a single domain with proper error handling."""
    domain = domain.strip()
    if not domain:
        return
        
    if not cli_mode and not silent:
        logger.info(f"\n[+] Starting scan for domain: {domain}")
    
    domain_temp_dir = os.path.join(temp_dir, re.sub(r'[^\w\-\.]', '_', domain))
    os.makedirs(domain_temp_dir, exist_ok=True)
    
    try:
        scripts = runner.list_scripts("~/tools/reconX/tools/moreurls/modules/")
        start_time = time.time()
        
        with ThreadPoolExecutor(max_workers=concurrency) as executor:
            futures = []
            for script in scripts:
                future = executor.submit(
                    runner.run_script,
                    script,
                    domain,
                    domain_temp_dir,
                    silent,
                    timeout
                )
                futures.append((future, script))

            completed = 0
            for future, script in futures:
                try:
                    return_code = future.result()
                    completed += 1
                    if not silent and not cli_mode:
                        # Show progress
                        logger.info(f"[{completed}/{len(scripts)}] Completed {script.rsplit('.', 1)[0]} for {domain}")
                    if return_code != 0 and not cli_mode and not silent:
                        logger.warning(f"Script {script} failed with return code {return_code}")
                except Exception as e:
                    if not cli_mode and not silent:
                        logger.error(f"Error running script {script}: {str(e)}")

        # Calculate execution time
        elapsed_time = time.time() - start_time
        
        runner.consolidate_output(domain_temp_dir, output_file, cli_mode)
        
        if not cli_mode and not silent:
            logger.info(f"[+] Scan for {domain} completed in {elapsed_time:.2f} seconds")
            if output_file:
                logger.info(f"[+] Results for {domain} saved to {output_file}")
            
    except Exception as e:
        if not cli_mode and not silent:
            logger.error(f"Error processing domain {domain}: {str(e)}")

def main():
    # Create better argument descriptions
    parser = argparse.ArgumentParser(
        description="URL Collection Script Runner",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  python reconx.py -d example.com -o urls.txt -c 5 --cli
  python reconx.py -l domains.txt -o output/results.txt -t 3 -c 5 -to 600
  python reconx.py -lm
  """
    )
    
    # Required arguments group
    required = parser.add_argument_group('Required (one of these)')
    group = required.add_mutually_exclusive_group(required=True)
    group.add_argument('-d', '--domain', help="Single domain to scan")
    group.add_argument('-l', '--list', help="File containing list of domains (one per line)")
    group.add_argument('-lm', '--list-modules', action='store_true',
                      help="List available modules and exit")
    
    # Output options group
    output = parser.add_argument_group('Output options (at least one required)')
    output_group = output.add_mutually_exclusive_group(required=False)
    output_group.add_argument('-o', '--output', help="Output file for results")
    output_group.add_argument('--cli', action='store_true',
                      help="Display results in terminal")
    
    # Performance options group
    performance = parser.add_argument_group('Performance options')
    performance.add_argument('-c', '--concurrency', type=int, default=5,
                      help="Number of parallel scripts per domain (Default: 5)")
    performance.add_argument('-t', '--threads', type=int, default=2,
                      help="Number of parallel domains from list (Default: 2)")
    performance.add_argument('-to', '--timeout', type=int, default=300,
                      help="Module timeout in seconds (Default: 300)")
    performance.add_argument('-nt', '--no-timeout', action='store_true',
                      help="Disable timeout for modules")
    
    # Other options
    parser.add_argument('-s', '--silent', action='store_true',
                      help="Hide URLs and detailed output")

    args = parser.parse_args()
    
    runner = ScriptRunner()
    
    # Apply silent mode to logger if needed
    if args.silent:
        logger.setLevel(logging.INFO)
        runner.silent_mode = True
    
    if args.cli:
        runner.cli_mode = True
        # In CLI mode, set silent mode for clean output
        logger.setLevel(logging.WARNING)
    
    if args.output:
        runner.output_mode = True
    
    # Handle list modules request
    if args.list_modules:
        modules_dir = "~/tools/reconX/tools/moreurls/modules/"
        try:
            scripts = runner.list_scripts(modules_dir)
            logger.info(f"Available modules ({len(scripts)} total):")
            for script in scripts:
                logger.info(f" - {script.rsplit('.', 1)[0]}")
            return 0
        except FileNotFoundError as e:
            logger.error(f"Error: {str(e)}")
            return 1

    # Validate required arguments
    if not args.output and not args.cli:
        logger.error("Error: Provide either -o (output file) or --cli for terminal output.")
        parser.print_help()
        return 1
    
    # Create a more unique temporary directory for parallel runs
    temp_dir_prefix = f"reconx_{os.getpid()}_"
    
    try:
        with tempfile.TemporaryDirectory(prefix=temp_dir_prefix) as temp_dir:
            # Process domain list
            if args.list:
                try:
                    with open(args.list, 'r') as f:
                        domains = [line.strip() for line in f if line.strip() and not line.startswith('#')]
                    
                    if not domains:
                        logger.error(f"No valid domains found in {args.list}")
                        return 1
                        
                    logger.info(f"Found {len(domains)} domains to process")
                    
                    start_time = time.time()
                    with ThreadPoolExecutor(max_workers=args.threads) as executor:
                        # FIX: build a future→domain mapping so as_completed can
                        # correctly associate each completed future with its domain.
                        future_to_domain = {}
                        for domain in domains:
                            future = executor.submit(
                                process_domain,
                                domain,
                                runner,
                                args.output,
                                args.concurrency,
                                args.silent,
                                None if args.no_timeout else args.timeout,
                                args.cli,
                                temp_dir
                            )
                            future_to_domain[future] = domain
                        
                        # Use as_completed to track progress
                        total = len(future_to_domain)
                        completed = 0
                        for future in as_completed(future_to_domain):
                            domain = future_to_domain[future]
                            completed += 1
                            if not args.silent and not args.cli:
                                logger.info(f"Progress: {completed}/{total} domains processed")
                            try:
                                future.result()
                            except Exception as e:
                                if not args.cli and not args.silent:
                                    logger.error(f"Error processing domain {domain}: {str(e)}")
                    
                    elapsed_time = time.time() - start_time
                    if not args.silent and not args.cli:
                        logger.info(f"\nAll {len(domains)} domains processed in {elapsed_time:.2f} seconds")
                
                except FileNotFoundError:
                    logger.error(f"Domain list file not found: {args.list}")
                    return 1
                except Exception as e:
                    logger.error(f"Error processing domain list: {str(e)}")
                    return 1
            
            # Process single domain
            else:
                process_domain(
                    args.domain,
                    runner,
                    args.output,
                    args.concurrency,
                    args.silent,
                    None if args.no_timeout else args.timeout,
                    args.cli,
                    temp_dir
                )

            # Display CLI results if requested
            if args.cli:
                runner.display_cli_results()
                
            # Show final output file information
            if args.output and not args.cli and not args.silent:
                try:
                    with open(args.output, 'r') as f:
                        count = sum(1 for _ in f)
                    logger.info(f"\n[+] Total URLs saved to {args.output}: {count}")
                except Exception:
                    pass

    except Exception as e:
        logger.error(f"Fatal error: {str(e)}")
        return 1
        
    return 0

if __name__ == "__main__":
    sys.exit(main())
