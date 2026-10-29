#!/bin/zsh
cd "${0:A:h}"
if ! command -v node >/dev/null || ! command -v npm >/dev/null; then
  echo 'Please install Node.js first: https://nodejs.org/'
  read -r '?Press Enter to close.'
  exit 1
fi
if [ ! -d node_modules ]; then
  npm ci || exit 1
fi
echo 'iPhone: sign in to the same Expo account on this computer and in Expo Go.'
echo 'If needed, run npx expo login in a separate terminal in this folder.'
npm start
