// art v3 registry: species drawn by the layered art system. Same local frame as Rig.tsx (facing right, origin = ground
// point under the body centre, same skeleton anchors), so GEO and headPos in Rig.tsx stay valid for these kinds.
import React from 'react';
import type {PA} from './core';
import {Lion,Tiger} from './cats';
import {BEARS} from './bears';
import {APES} from './apes';
import {HEAVY} from './heavy';
import {SWIMMERS} from './swim';
export type ArtFC=React.FC<{p:PA;t:number}>;
export const ART:Record<string,ArtFC>={lion:Lion,tiger:Tiger,...BEARS,...APES,...HEAVY,...SWIMMERS};
