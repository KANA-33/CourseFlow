import {Platform} from 'react-native';
import Constants from 'expo-constants';
import {makeCanvasApi} from './canvasApi.mjs';
import {resolveApiBase} from './mobileConnection.mjs';

export const apiBase=resolveApiBase({override:process.env.EXPO_PUBLIC_API_URL,platform:Platform.OS,
  hostname:typeof window!=='undefined'?window.location?.hostname:null,
  hostUri:Constants.expoConfig?.hostUri || Constants.expoGoConfig?.debuggerHost});
export const api=makeCanvasApi(apiBase,fetch,null,{useBearer:Platform.OS!=='web'});
