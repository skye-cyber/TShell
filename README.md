# TShell - Secure Terminal Communication Utility

TShell is a secure, encrypted terminal communication tool that enables protected client-server interactions with user authentication and file transfer capabilities.

## Features

- 🔐 **Secure Communication**: End-to-end encryption using modern cryptography
- 👥 **User Management**: Registration and authentication system
- 📁 **File Transfer**: Secure file handling capabilities
- 🛡️ **Session Management**: Robust session handling for multiple clients
- 💻 **CLI Interface**: Easy-to-use command line interface

## Installation

### Prerequisites
- Python 3.7+
- pip package manager

### Install from source
```bash
git clone <repository-url>
cd TShell
pip install -r requirements.txt
pip install -e .
```

## Usage

### Server Commands

**Start the server:**
```bash
tshell runserver
```

**Initialize server with user registration:**
```bash
tshell runserver --init
```

### Client Commands

**Register a new user:**
```bash
tshell client --register
```

**Login and start client:**
```bash
tshell client --login
```

## Project Structure

```
TShell/
├── shell/
│   ├── cli/           # Command line interface
│   │   └── main.py    # CLI entry point
│   ├── client/        # Client-side components
│   │   ├── client.py       # Main client logic
│   │   ├── crypto_utils.py # Cryptographic utilities
│   │   └── file_handler.py # File transfer handling
│   ├── server/        # Server-side components
│   │   ├── server.py        # Main server logic
│   │   ├── session_manager.py # Session management
│   │   └── user_manager.py   # User authentication
│   └── shared/        # Shared components
│       ├── constants.py     # Application constants
│       └── protocol.py      # Communication protocol
├── requirements.txt   # Python dependencies
├── setup.py          # Package configuration
└── version.txt       # Version information
```

## Dependencies

- `cryptography>=3.4` - Core cryptographic functionality
- `pycryptodome>=3.10` - Additional crypto utilities
- `getpass` - Secure password input

## Security Features

- Encrypted communication channels
- Secure user authentication
- Protected file transfers
- Session-based security

## Development

### Setting up development environment
```bash
pip install -r requirements.txt
pip install -e .
```

### Running tests
```bash
# No tests yet
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

## License
This program is free software: you can redistribute it and/or modify
    it under the terms of the GNU General Public License as published by
    the Free Software Foundation, either version 3 of the License, or
    (at your option) any later version.

    This program is distributed in the hope that it will be useful,
    but WITHOUT ANY WARRANTY; without even the implied warranty of
    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
    GNU General Public License for more details.

    You should have received a copy of the GNU General Public License
    along with this program.  If not, see <https://www.gnu.org/licenses/>.
    
  See the LICENSE file for more details. See the [LICENSE](LICENSE) file for details.

## Support

For issues and questions, please open an issue in the project repository.

---

**Note**: This tool is designed for secure communications and should be used in compliance with applicable laws and regulations.
