## 🏃‍♂️ Running Source Code
### 🛠️ Set-Up

**Clone the Repository**: 
Start by cloning the repository to your local machine.
   ```bash
   git clone https://github.com/atodorov284/fai_assignment1.git
   cd fai_assignment1
   ```
**Set Up Package Environment**:
    Download uv package manager by running the following command:
    
   ```bash
   pip install uv
   ```

   If error such as *externally-managed-environment* is met, run the following command instead:

   ```bash
   pip install uv --break-system-packages
   ```
   
   Make sure all dependencies are installed by running the following command:
   
   ```bash
   uv sync
   ```

   This command will create a virtual environment with the corresponding Python version and install all necessary requirements for this project. Then, activate the virtual environment according to the specifics of your device. For instance:
   ```bash
   source .venv/bin/activate
   ```

**Running the Game**:
    The game config is located in ```main.py```. To run the game, type:
    
   ```bash
   python main.py
   ```