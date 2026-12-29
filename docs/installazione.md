# Installazione

Serve **Ubuntu 24.04** sul PC. Due strade:

- **Ubuntu installato sul PC**, anche accanto a Windows. È la scelta migliore per Gazebo e,
  più avanti, per collegare hardware vero.
- **WSL2 su Windows**: da PowerShell `wsl --install -d Ubuntu-24.04`. Basta per i test e per
  iniziare subito; la finestra 3D può essere più lenta.

## 1. Scarica e installa

```bash
sudo apt install -y git
git clone https://github.com/quietsolder/ros2-drone-fault-testing.git
cd ros2-drone-fault-testing
./scripts/setup_ubuntu.sh --gazebo
```

Lo script installa ROS 2 Jazzy, MAVROS e Gazebo e compila ArduPilot. Chiede la password di
amministratore. Se si interrompe, rilancialo.

## 2. Apri l'ambiente

In **ogni nuovo terminale**, dalla cartella del progetto:

```bash
source env.sh
```

## 3. Fai volare la missione

```bash
ros2 launch drone_mission sim.launch.py gazebo:=true
```

Dopo circa 30 secondi il drone decolla, percorre un quadrato di 10 m e atterra. Mentre vola,
apri un secondo terminale, `source env.sh`, e guarda cosa succede:

```bash
ros2 node list                                  # i programmi attivi
ros2 topic echo /mission/state                  # lo stato della missione
ros2 topic echo /mavros/local_position/pose     # la posizione
ros2 topic info -v /mavros/setpoint_position/local   # chi pubblica e chi ascolta
```

## 4. Lancia i test

```bash
python -m pytest -v src/drone_fault_tests/test
```

Un solo guasto: aggiungi `-k gps`, `-k low_battery` oppure `-k link_loss`. Chiudi prima la
simulazione del punto 3, perché usano le stesse porte.

## Se qualcosa non va

| Sintomo | Rimedio |
|---|---|
| `ros2: command not found` | manca `source env.sh` in questo terminale |
| `arducopter not found` | rilancia lo script di installazione |
| la missione resta in `ARMING` | attendi: ArduPilot aspetta GPS e filtro di posizione |
| `Address already in use` | c'è un'altra simulazione aperta: `pkill arducopter` |
