# Enforcement Automaton 

## Model

- We want to create a model that associates each state with its permitted syscalls
- For now, we will assume that each state represents a basic block. 
- We will store each DFA as a JSON object with four major fields:
  - Metadata
  - Initial State
  - States
  - Transitions
