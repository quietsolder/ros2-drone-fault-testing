# Esercizi

Il codice della missione funziona già. Questi tre pezzi li scrivi tu: sono i concetti di ROS 2
che a un colloquio ti chiederanno di spiegare. All'inizio i test falliscono, ed è normale.

Prima di iniziare leggi `src/drone_mission/drone_mission/mission_node.py`: contiene un esempio
funzionante di quasi tutto quello che ti serve.

Dopo ogni modifica:

```bash
colcon build --symlink-install && source env.sh
python -m pytest src/drone_exercises/test -k ex1   # poi ex2, ex3
```

## 1. Topic e parametri

**File:** `src/drone_exercises/drone_exercises/battery_monitor.py`

Scrivi un nodo che ascolta la tensione della batteria e pubblica `True` su `/battery/low`
quando scende sotto una soglia. Segui i quattro TODO.

**Sai spiegarlo?**
- Che differenza c'è tra un nodo e un topic?
- Perché la soglia è un parametro e non un numero scritto nel codice?
- Cosa succede se togli `qos_profile_sensor_data` mentre MAVROS pubblica in "best effort"?

## 2. Servizi

**File:** `mission_node.py` e `mission_logic.py` in `src/drone_mission/drone_mission/`

Aggiungi il servizio `/mission/abort`, di tipo `std_srvs/srv/Trigger`, che porta la missione in
`ABORTED` e risponde `success=True`.

- In `mission_logic.py` c'è già `_abort(reason)`: serve un metodo pubblico che lo usi.
- In `mission_node.py` ti serve `self.create_service(tipo, nome, callback)`.
- Aggiungi `std_srvs` alle dipendenze in `package.xml`.

**Sai spiegarlo?**
- Quando useresti un servizio e quando un topic?
- Dopo l'abort il drone in volo resta fermo in GUIDED. È sicuro? Cosa cambieresti?

## 3. Launch file

**File:** `src/drone_exercises/launch/monitor.launch.py`

Fai partire `battery_monitor` con `low_voltage` a 11.1. Prendi spunto da
`src/drone_mission/launch/sim.launch.py`.

**Sai spiegarlo?**
- Cosa ti dà un launch file rispetto a tre terminali aperti a mano?

## Poi: un guasto tuo

Aggiungi in `test_faults.py` un test con il vento forte, usando `SIM_WIND_SPD`. Prima di
scriverlo decidi il criterio: quanto può allontanarsi il drone dalla rotta perché il test passi?
Questa è la parte in cui la tua esperienza di tester conta di più.
