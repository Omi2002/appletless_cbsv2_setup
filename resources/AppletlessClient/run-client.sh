#!/bin/bash

JAVA_OPTS="-Xmx512M"
JAR_FILE="ClientSideApplication.jar"
PROPS_FILE="ClientSystemUrl.properties"

java $JAVA_OPTS -jar "$(dirname "$0")/$JAR_FILE" "$(dirname "$0")/$PROPS_FILE"

echo "This script will close after 1 second..."
sleep 1
echo "Closing now..."
exit 0
