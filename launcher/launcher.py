#!/usr/bin/env python3
"""Offline validation only. This program never opens a terminal or connection."""
import ipaddress
import json
import os
import re
import stat
import sys


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate field')
        result[key] = value
    return result


def valid_config(data):
    keys = {'vm', 'ssh_host', 'ssh_user', 'ssh_port', 'expected_exit_ip', 'exit_node_ip', 'known_hosts'}
    if not isinstance(data, dict) or set(data) != keys:
        return False
    if not isinstance(data['vm'], str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,62}', data['vm']):
        return False
    if not isinstance(data['ssh_user'], str) or not re.fullmatch(r'[a-z_][a-z0-9_-]{0,31}', data['ssh_user']):
        return False
    if type(data['ssh_port']) is not int or not 1 <= data['ssh_port'] <= 65535:
        return False
    path = data['known_hosts']
    if not isinstance(path, str) or not path or '\x00' in path or not os.path.isabs(path):
        return False
    try:
        if not all(isinstance(data[k], str) for k in ('ssh_host', 'exit_node_ip', 'expected_exit_ip')):
            return False
        for key in ('ssh_host', 'exit_node_ip', 'expected_exit_ip'):
            if '%' in data[key]:
                return False
            ipaddress.ip_address(data[key])
        if not ipaddress.ip_address(data['expected_exit_ip']).is_global:
            return False
    except ValueError:
        return False
    return True


def main(argv):
    if len(argv) != 2 or argv[0] != 'check':
        print('usage: launcher.py check CONFIG', file=sys.stderr)
        return 2
    try:
        fd = os.open(argv[1], os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
        with os.fdopen(fd, 'rb') as config:
            if not stat.S_ISREG(os.fstat(config.fileno()).st_mode):
                raise ValueError('not a regular file')
            raw = config.read(65537)
    except (OSError, ValueError):
        print('configuration unavailable; launch blocked', file=sys.stderr)
        return 1
    try:
        data = json.loads(raw.decode('utf-8'), object_pairs_hook=unique_object) if len(raw) <= 65536 else None
    except (ValueError, UnicodeError, RecursionError):
        data = None
    if not valid_config(data):
        print('invalid configuration; launch blocked', file=sys.stderr)
        return 1
    print('configuration syntax valid; SSH host key, VM, exit, service and runtime protection unverified; launch blocked', file=sys.stderr)
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
