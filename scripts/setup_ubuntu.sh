#!/usr/bin/env bash
# Install everything on Ubuntu 24.04: ROS 2 Jazzy, MAVROS, ArduPilot SITL, and this project.
#   ./scripts/setup_ubuntu.sh            tests and simulation without the 3D view
#   ./scripts/setup_ubuntu.sh --gazebo   also Gazebo Harmonic and the ArduPilot plugin
# It can be run again: finished steps are skipped.
set -euo pipefail

ARDUPILOT_VERSION=Copter-4.7.3
ARDUPILOT_HOME=${ARDUPILOT_HOME:-$HOME/ardupilot}
GAZEBO_PLUGIN=${GAZEBO_PLUGIN:-$HOME/ardupilot_gazebo}
REPO=$(cd "$(dirname "$0")/.." && pwd)
GAZEBO=false
[[ ${1:-} == --gazebo ]] && GAZEBO=true

. /etc/os-release
if [[ $VERSION_ID != 24.04 ]]; then
  echo "This script needs Ubuntu 24.04, found $PRETTY_NAME" >&2
  exit 1
fi
step() { printf '\n== %s\n' "$*"; }

step "ROS 2 package source"
sudo apt-get update -q
sudo apt-get install -y -q curl git ca-certificates software-properties-common
sudo add-apt-repository -y universe
if ! dpkg -s ros2-apt-source >/dev/null 2>&1; then
  latest=$(curl -fsSLI -o /dev/null -w '%{url_effective}' \
    https://github.com/ros-infrastructure/ros-apt-source/releases/latest)
  version=${latest##*/}
  deb=$(mktemp --suffix=.deb)
  curl -fsSL -o "$deb" "https://github.com/ros-infrastructure/ros-apt-source/releases/download/$version/ros2-apt-source_$version.${VERSION_CODENAME}_all.deb"
  sudo dpkg -i "$deb"
  sudo apt-get update -q
fi

step "ROS 2 Jazzy and MAVROS"
sudo apt-get install -y -q ros-jazzy-ros-base ros-jazzy-mavros ros-jazzy-mavros-extras \
  ros-jazzy-rmw-fastrtps-cpp python3-colcon-common-extensions python3-pytest python3-venv \
  build-essential ccache
[[ -f /usr/share/GeographicLib/geoids/egm96-5.pgm ]] ||
  sudo /opt/ros/jazzy/lib/mavros/install_geographiclib_datasets.sh

step "Python environment"
[[ -d $REPO/.venv ]] || python3 -m venv --system-site-packages "$REPO/.venv"
touch "$REPO/.venv/COLCON_IGNORE"
"$REPO/.venv/bin/pip" install -q pymavlink empy==3.3.4 pexpect future MAVProxy

step "ArduPilot $ARDUPILOT_VERSION"
if [[ ! -d $ARDUPILOT_HOME ]]; then
  git clone --depth 1 --branch "$ARDUPILOT_VERSION" --recurse-submodules --shallow-submodules \
    https://github.com/ArduPilot/ardupilot.git "$ARDUPILOT_HOME"
fi
if [[ ! -x $ARDUPILOT_HOME/build/sitl/bin/arducopter ]]; then
  (. "$REPO/.venv/bin/activate" && cd "$ARDUPILOT_HOME" &&
    ./waf configure --board sitl && ./waf copter)
fi

if $GAZEBO; then
  step "Gazebo Harmonic and the ArduPilot plugin"
  sudo apt-get install -y -q ros-jazzy-ros-gz rapidjson-dev libopencv-dev \
    libgstreamer1.0-dev libgstreamer-plugins-base1.0-dev gstreamer1.0-plugins-bad \
    gstreamer1.0-libav gstreamer1.0-gl
  [[ -d $GAZEBO_PLUGIN ]] ||
    git clone --depth 1 https://github.com/ArduPilot/ardupilot_gazebo.git "$GAZEBO_PLUGIN"
  (set +u; . /opt/ros/jazzy/setup.bash; export GZ_VERSION=harmonic
    cmake -S "$GAZEBO_PLUGIN" -B "$GAZEBO_PLUGIN/build" -DCMAKE_BUILD_TYPE=RelWithDebInfo
    cmake --build "$GAZEBO_PLUGIN/build" -j "$(nproc)")
fi

step "This project"
(set +u; . /opt/ros/jazzy/setup.bash; cd "$REPO"; colcon build --symlink-install)
cat > "$REPO/env.sh" <<ENV
# Written by scripts/setup_ubuntu.sh. Run "source env.sh" in every new terminal.
source /opt/ros/jazzy/setup.bash
source "$REPO/install/setup.bash"
source "$REPO/.venv/bin/activate"
export ARDUPILOT_HOME="$ARDUPILOT_HOME"
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
export GZ_SIM_SYSTEM_PLUGIN_PATH="$GAZEBO_PLUGIN/build:\${GZ_SIM_SYSTEM_PLUGIN_PATH:-}"
export GZ_SIM_RESOURCE_PATH="$GAZEBO_PLUGIN/models:$GAZEBO_PLUGIN/worlds:\${GZ_SIM_RESOURCE_PATH:-}"
ENV
step "Done. Now run: source env.sh"
