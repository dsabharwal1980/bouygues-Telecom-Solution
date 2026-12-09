#!/bin/bash
cd /workspace/Atlas/build && sf org display --target-org salesforce-1zm7lm --verbose --json > org.json 2>/dev/null && python3 "$@"
