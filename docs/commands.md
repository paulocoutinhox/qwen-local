# Commands

Run Make from the project root. Use `make setup` before other tasks, except `help` and `clean`.

| Task | Behavior |
| --- | --- |
| `make help` | List tasks. |
| `make install` | Install missing uv and llama.cpp via Homebrew. |
| `make deps` | Synchronize the locked Python environment. |
| `make setup` | Install tools and sync dependencies. |
| `make download` | Download or resume the selected quantization. |
| `make verify` | Recalculate model SHA-256 checksums. |
| `make start` | Start the selected server and wait for readiness. |
| `make stop` | Stop the owned server. |
| `make restart` | Stop and start with the selected settings. |
| `make status` | Inspect owned server configuration and health. |
| `make logs` | Follow server and memory guard logs. |
| `make run` | Stream chat using matching server settings. |
| `make demo` | Start, stream, and stop if the demo started the server. |
| `make all` | Setup, doctor, download and demo. |
| `make command` | Print the exact native server command; does not start it. |
| `make doctor` | Native runtime and OS checks. |
| `make profiles` | List the named profile settings. |
| `make hardware` | Print hardware and OS information. |
| `make monitor` | Show memory pressure, system swap and server RSS every three seconds. |
| `make benchmark` | Run two controlled samples with the selected profile. |
| `make benchmark-all` | Compare the four standard profiles. |
| `make optimize` | Benchmark all profiles and persist the selected eligible one. |
| `make performance` | Print the saved optimization report (historical data). |
| `make format` | Sort imports and format with Ruff. |
| `make lint` | Check lint and formatting. |
| `make test` | Run offline tests. |
| `make check` | Run lint and tests. |
| `make clean` | Remove virtual environment and Python/Ruff caches, keeping weights and runtime state. |

## Examples

```bash
make start PROFILE=performance
make run PROFILE=performance PROMPT='Implement a C++ thread pool.' OUTPUT=output/thread-pool.md
make restart PROFILE=eco
make stop
make benchmark-all
make optimize
make start PROFILE=auto
```

Stop the server before running benchmarks, cleaning the environment or replacing the project. Do not send Cline requests during a benchmark. `make stop` does not need the active profile. `make run` must use matching server parameters, or explicitly restart the server. `PROMPT` and `OUTPUT` are optional; existing output files are never overwritten.
