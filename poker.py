# Commented out IPython magic to ensure Python compatibility.
# %%bash
# pip install git+https://github.com/ishikota/PyPokerEngine.git #Git Repository

from pypokerengine.players import BasePokerPlayer
from pypokerengine.api.game import setup_config, start_poker
from pypokerengine.utils.card_utils import gen_cards, estimate_hole_card_win_rate
import random

#Types of players (Non model)

class RandomPlayer(BasePokerPlayer):

    def declare_action(self, valid_actions, hole_card, round_state):
        actions = {a['action']: a for a in valid_actions} #Cannot raise if out of chips
        action = random.choice(list(actions.keys()))

        if action == 'raise':

            max_amount = actions[action]['amount']['max'] #Don't care for the americanised spelling
            min_amount = actions[action]['amount']['min']

            if random.random() < 0.5:
                return action, min_amount #Should prevent random from raising to high too often

            max_val = max(min_amount, max_amount - 300)
            ammount = random.randint(min_amount, max_val)

            ammount = max(ammount, min_amount) #In case max amount-300 is less than 0
            return action, ammount
        else:
            return action, actions[action]['amount'] #Call or fold

    def receive_game_start_message(self, game_info):
        pass

    def receive_round_start_message(self, round_count, hole_card, seats):
        pass

    def receive_street_start_message(self, street, round_state):
        pass

    def receive_game_update_message(self, action, round_state):
        pass

    def receive_round_result_message(self, winners, hand_info, round_state):
        pass


class HonestPlayer(BasePokerPlayer): #Modified version of HonestPlayer from Github. Instead of calling above a certain win threshold, this player will raise according to how good their hand is

    def declare_action(self, valid_actions, hole_card, round_state):

        community_card = round_state['community_card']

        win_rate = estimate_hole_card_win_rate(
            nb_simulation=100,
            nb_player=self.nb_player,
            hole_card=gen_cards(hole_card),
            community_card=gen_cards(community_card)
        )

        actions = {a['action']: a for a in valid_actions}

        if win_rate >= 1.5 / self.nb_player: #Raise when hand is strong
            if 'raise' in actions:
                return 'raise', actions['raise']['amount']['min']
            else:
                return 'call', actions['call']['amount']
        elif win_rate >= 0.8 / self.nb_player: #Call if hand okay
            return 'call', actions['call']['amount']
        else:
            return 'fold', actions['fold']['amount']

    def receive_game_start_message(self, game_info):
        self.nb_player = game_info['player_num']

    def receive_round_start_message(self, round_count, hole_card, seats):
        pass

    def receive_street_start_message(self, street, round_state):
        pass

    def receive_game_update_message(self, action, round_state):
        pass

    def receive_round_result_message(self, winners, hand_info, round_state):
        pass

class BluffPlayer(BasePokerPlayer):

    def declare_action(self, valid_actions, hole_card, round_state):

        community_card = round_state['community_card']
        win_rate = estimate_hole_card_win_rate(
            nb_simulation=100,
            nb_player=self.nb_player,
            hole_card=gen_cards(hole_card),
            community_card=gen_cards(community_card)
        )

        actions = {a['action']: a for a in valid_actions}

        if win_rate < 0.8 / self.nb_player: #Bluff weak hands to scare off other players
            if 'raise' in actions:
                return 'raise', actions['raise']['amount']['min']
            else:
                return 'call', actions['call']['amount']
        else:
            return 'call', actions['call']['amount'] #Call on good hands

    def receive_game_start_message(self, game_info):
        self.nb_player = game_info['player_num']

    def receive_round_start_message(self, round_count, hole_card, seats):
        pass

    def receive_street_start_message(self, street, round_state):
        pass

    def receive_game_update_message(self, action, round_state):
        pass

    def receive_round_result_message(self, winners, hand_info, round_state):
        pass

class PassivePlayer(BasePokerPlayer):

    def declare_action(self, valid_actions, hole_card, round_state):

        community_card = round_state['community_card']

        win_rate = estimate_hole_card_win_rate(
            nb_simulation=100,
            nb_player=self.nb_player,
            hole_card=gen_cards(hole_card),
            community_card=gen_cards(community_card)
        )

        actions = {a['action']: a for a in valid_actions}

        #Fold unless hand is excellent
        if win_rate >= 2.0 / self.nb_player:
            return 'call', actions['call']['amount']
        else:
            return 'fold', actions['fold']['amount']

    def receive_game_start_message(self, game_info):
        self.nb_player = game_info['player_num']

    def receive_round_start_message(self, round_count, hole_card, seats):
        pass

    def receive_street_start_message(self, street, round_state):
        pass

    def receive_game_update_message(self, action, round_state):
        pass

    def receive_round_result_message(self, winners, hand_info, round_state):
        pass
class CallerPlayer(RandomPlayer):

    def declare_action(self, valid_actions, hole_card, round_state):
      for action in valid_actions:
        if action["action"] == "call":
          return "call", action["amount"]
class FolderPlayer(CallerPlayer):
    def declare_action(self, valid_actions, hole_card, round_state):
      street = round_state["street"]
      actions_this_street = round_state["action_histories"][street]

      for action in actions_this_street:
        if action["action"] == "RAISE":
          return "fold", 0
      return super().declare_action(valid_actions, hole_card, round_state)
class StackAwarePlayer(HonestPlayer):
  def receive_game_start_message(self, game_info):
    #honestplayer saves player count to estimate hand strength
      super().receive_game_start_message(game_info)
      self.starting_stack = game_info["rule"]["initial_stack"]

  def receive_round_start_message(self, round_count, hole_card, seats):
      for player in seats:
        if player["uuid"] == self.uuid:
          #check our own stack once per hand so the strategy stays the same when betting
          self.behind = player["stack"] < self.starting_stack
          break
  def play_aggressively(self, valid_actions):
    for action in valid_actions:
      if action["action"] == "raise":
        min_raise = action["amount"]["min"]

        #engine can list 'raise' even when raising is unavailable
        if min_raise > 0:
          return "raise", min_raise
    # if raising is unavailable call or check
    for action in valid_actions:
      if action["action"] == "call":
        return "call", action["amount"]
#To Do - Add more player types (No more than 10)

class TiltPlayer(StackAwarePlayer):
  def declare_action(self, valid_actions, hole_card, round_state):
    #Wehn behind, tilt tries to raise even with a weak hand
    if self.behind:
      return self.play_aggressively(valid_actions)
      #otherwise use honestplayer's usual hand strength thresholds
    return super().declare_action(valid_actions, hole_card, round_state)
class PanicPlayer(StackAwarePlayer):
  def declare_action(self, valid_actions, hole_card, round_state):
      #When behind panic switches to passive player's strong hand rule
      if self.behind:
        return PassivePlayer.declare_action(self, valid_actions, hole_card, round_state)
      #at or above the starting stack panic tries to raise with any hand
      return self.play_aggressively(valid_actions)

#Panic - Plays aggressivly until they start losing chips, in which case, they start to play more carfeully



opponents_pool = [
    ("Honest", HonestPlayer()),
    ("Bluff", BluffPlayer()),
    ("Random", RandomPlayer()),
    ("Passive", PassivePlayer()),
    ("Caller", CallerPlayer()),
    ("Folder", FolderPlayer()),
    ("Tilt", TiltPlayer()),
    ("Panic", PanicPlayer())
]

import numpy as np
from collections import defaultdict
from pypokerengine.players import BasePokerPlayer
from pypokerengine.utils.card_utils import gen_cards, estimate_hole_card_win_rate

def _rank_to_char(self, rank: int) -> str: #Imported from card.py
        """Convert the int rank to char used by the `EvaluationCard` object."""
        return {
            2: "2",
            3: "3",
            4: "4",
            5: "5",
            6: "6",
            7: "7",
            8: "8",
            9: "9",
            10: "T",
            11: "J",
            12: "Q",
            13: "K",
            14: "A",
        }[rank]

class Agent(BasePokerPlayer):

    def __init__(self, alpha=0.1, gamma=0.85, nb_simulation=100):

        super().__init__()

        self.alpha = alpha
        self.initial_alpha = alpha
        self.gamma = gamma
        self.nb_simulation = nb_simulation
        self.round_count = 0

        #state -> action -> value
        self.q_table = defaultdict(lambda: {"fold": 0.0, "call": 0.0, "raise": 0.0})
        self.opponent_raises = defaultdict(int)
        # Keep track of active actions to build dynamic profiling states
        self.opponent_history = defaultdict(lambda: {"honest_raise": 0, "bluff_raise": 0, "fold": 0, "total_actions": 0})
        self.uuid_to_name = {}
        self.last_state = None
        self.last_action = None
        self.initial_chips = 0
        self.last_chips = 0

    def _get_state(self, win_rate, round_state):

        #Covert win rate ranges to discrete states
        if win_rate < 0.35:
            w = 0 #Weak hand
        elif win_rate < 0.50:
            w = 1 #Decent hand
        elif win_rate < 0.65:
            w = 2 #Good hand
        elif win_rate < 0.80:
            w = 3 #Great hand
        else:
            w = 4 #Amazing hand

        table = round_state['street'] #State of the cards on the table

        opponents = []

        for player in round_state['seats']:

            if player['uuid'] != self.uuid:

                name = self.uuid_to_name.get(player['uuid'], "Unknown")

                hist = self.opponent_history[name]
                total = hist["total_actions"]

                if total < 3:
                    profile = 0
                else:
                    fold_rate = hist["fold"] / total
                    total_raises = hist["honest_raise"] + hist["bluff_raise"]
                    bluff_ratio = (hist["bluff_raise"] / total_raises) if total_raises > 0 else 0.0

                    # Quantize behavior into discrete strategy indicators
                    if fold_rate < 0.1:
                        profile = 1  #Caller
                    elif fold_rate > 0.6:
                        profile = 2  #Folder
                    elif bluff_ratio > 0.4:
                        profile = 3  #Aggressive
                    else:
                        profile = 0

                opponents.append(profile)
                opponents.sort() #Order should not matter

        opponents_stratagem = (opponents[0], opponents[1])

        return (w, table, opponents_stratagem)



    def declare_action(self, valid_actions, hole_card, round_state):

        community_card = round_state['community_card']

        win_rate = estimate_hole_card_win_rate(
            nb_simulation=self.nb_simulation,
            nb_player=self.nb_player,
            hole_card=gen_cards(hole_card),
            community_card=gen_cards(community_card)
        )

        actions = {a['action']: a for a in valid_actions}

        state = self._get_state(win_rate, round_state)
        q = self.q_table[state]
        action = {a: q[a] for a in actions.keys()}
        action = max(action, key=action.get)

        self.last_state = state
        self.last_action = action

        action_detail = actions[action]

        if action == 'raise':
            ammount = action_detail['amount']['min']
        else:
            ammount = action_detail['amount']

        return action, ammount

    def receive_game_start_message(self, game_info):
        self.nb_player = game_info['player_num']

        self.uuid_to_name.clear()
        for player in game_info['seats']:
            self.uuid_to_name[player['uuid']] = player['name']
            if player['uuid'] == self.uuid:
                self.initial_chips = player['stack'] #Set chips to starting value
                self.last_chips = self.initial_chips

    def receive_round_start_message(self, round_count, hole_card, seats):
        self.round_count += 1 #Update round count
        self.opponent_raises.clear() #Clear opponent raises

    def receive_street_start_message(self, street, round_state):
        pass

    def receive_game_update_message(self, action, round_state):
        player_name = self.uuid_to_name.get(action['player_uuid'], "")
        if action['player_uuid'] != self.uuid:
            self.opponent_history[player_name]["total_actions"] += 1
            if action['action'] == 'raise':
                self.opponent_raises[action['player_uuid']] += 1
            elif action['action'] == 'fold':
                self.opponent_history[player_name]["fold"] += 1

    def receive_round_result_message(self, winners, hand_info, round_state):

        community_card = round_state['community_card']

        for hand in hand_info:

            #print(hand_info) #Debug print statement to see how hand info displays

            uuid = hand['uuid']

            #Skip processing if hand is own (already recorded) or opponent folded
            if uuid != self.uuid and self.opponent_raises[uuid] > 0:

                cards = hand.get('hand', [])

                hole = cards.get('hole', [])

                hc = (hole['high'])

                lc = (hole['low'])

                hc = "S" + _rank_to_char(self, hc) #Set to arbitrary suit

                lc = "H" + _rank_to_char(self, lc) #Set to arbitrary suit

                cards = [hc, lc]

                #print(cards) #Debug print statement

                player_name = self.uuid_to_name.get(uuid, "")

                #Estimate hand strength
                strength = estimate_hole_card_win_rate(
                    nb_simulation=50, #Set lower to speed up rounds
                    nb_player=self.nb_player,
                    hole_card=gen_cards(cards),
                    community_card=gen_cards(community_card)
                )
                if strength >= 1.0 / self.nb_player: #Good hand
                    self.opponent_history[player_name]["honest_raise"] += self.opponent_raises[uuid]
                else: #Bluff
                    self.opponent_history[player_name]["bluff_raise"] += self.opponent_raises[uuid]

        chips = 0

        for player in round_state['seats']:
            if player['uuid'] == self.uuid:
                chips = player['stack'] #Set chips to current chip count
                break

        #Smooth reward to prevent q values from varying wildly from iteration to iteration
        r = (chips - self.last_chips) / 25.0
        if r > 0:
            r = r + 5.0  #Incentivise strategies that win chips
        elif chips <= 300:
            r = r - 30 #Penalise low chip values

        if self.last_state is not None and self.last_action is not None:
            q = self.q_table[self.last_state][self.last_action]
            max_q = 0.0
            for action in self.q_table[self.last_state]:
                max_q = max(max_q, self.q_table[self.last_state][action])
            q = q + self.alpha * (r + (self.gamma * max_q) - q)
            self.q_table[self.last_state][self.last_action] = q

        self.last_chips = chips

import random
from pypokerengine.api.game import setup_config, start_poker

MAX_ROUNDS = 50
INITIAL_STACK = 1000
SMALL_BLIND_AMOUNT = 10

learned_Agent = Agent()

training_rounds = 25
#training_rounds = 50
training_rounds = 100

for game in range(training_rounds):

    selected_opponents = random.sample(opponents_pool, 2)
    config = setup_config(max_round=MAX_ROUNDS, initial_stack=INITIAL_STACK, small_blind_amount=SMALL_BLIND_AMOUNT)
    config.register_player(name="Agent", algorithm=learned_Agent)

    for name, obj in selected_opponents:
        config.register_player(name=name, algorithm=obj)

    start_poker(config, verbose=0)

    if game == 0 or game == (training_rounds-1) or (game+1) % 10 == 0: #Print every 10 rounds so you can know approx how far into training (As well as first and last rounds) Change value from 10 to a higher number if doing 500+ tests
        opponent_names = [name for name, _ in selected_opponents]
        print(f"Game {game+1}/{training_rounds} finished - Opponents: {opponent_names[0], opponent_names[1]} - Chips: {learned_Agent.last_chips}")

import matplotlib.pyplot as plt
import random
from pypokerengine.api.game import setup_config, start_poker

chips = []

game_count = 25
game_count = 50


for game in range(game_count):
    opponents = random.sample(opponents_pool, 2)

    #Display opponents per round so we can see which opponents the Agent struggles with
    #for name, _ in opponents:
    #    print(name)
    #print("")

    config = setup_config(max_round=MAX_ROUNDS, initial_stack=INITIAL_STACK, small_blind_amount=SMALL_BLIND_AMOUNT)
    config.register_player(name="Agent", algorithm=learned_Agent)

    for name, alg in opponents:
        config.register_player(name=name, algorithm=alg)

    start_poker(config, verbose=0)

    chips.append(learned_Agent.last_chips)



plt.figure(figsize=(12, 6))
plt.plot(range(1, game_count+1), chips, marker='o', linestyle='-', color='g', label='Final Chips')
plt.axhline(y=1000, color='r', linestyle='--', label='Starting Chips (1000)')
plt.axhline(y=1150, color='c', linestyle='--', label='15% Improvement (1150)')
plt.axhline(y=1200, color='m', linestyle='--', label='20% Improvement (1200)')
plt.title("Trained Model Performance Over " + str(game_count) + " Evaluation Games")
plt.xlabel("Trial")
plt.ylabel("Chips")
plt.grid(True, linestyle='--', alpha=0.75)
plt.legend()
plt.show()

#Print evalutation

games_ahead = 0
games_at_15 = 0
games_at_20 = 0
for final_chips in chips:
    gain = final_chips - INITIAL_STACK
    perent_gain = (gain / INITIAL_STACK) * 100
    if gain > 0:
      games_ahead +=1
    if perent_gain >=15:
      games_at_15+=1
    if perent_gain >=20:
      games_at_20+=1
average_chips = sum(chips) / len(chips)
average_gain = average_chips - INITIAL_STACK
average_percent_gain = (average_gain / INITIAL_STACK) * 100

print("Games played:", len(chips))
print("Average final chips:", round(average_chips,2))
print("Average chip gain:", round(average_gain,2))
print("Average percent gain:", round(average_percent_gain,2))
print("Games above starting stack:", games_ahead)
print("Games with at least 15%", games_at_15)
print("Games with at least 20%", games_at_20)

from statistics import median

# Measure each game's result relative to its starting stack.
gains = []
for final_chips in chips:
    gains.append(final_chips - INITIAL_STACK)

average_gain = sum(gains) / len(gains)
median_gain = median(gains)
average_percent_gain = 100 * average_gain / INITIAL_STACK

# Separate wins and losses to see how often and by how much the agent gained or lost.
profits = []
losses = []
for gain in gains:
    if gain > 0:
        profits.append(gain)
    elif gain < 0:
        losses.append(-gain)

print(f"Average gain per game: {average_gain:+.1f} chips ({average_percent_gain:+.1f}%)")
print(f"Median gain per game:  {median_gain:+.1f} chips")
print(f"Finished ahead:        {len(profits)} of {len(gains)} games")
print(f"Finished behind:       {len(losses)} of {len(gains)} games")
print(f"Broke even:            {len(gains) - len(profits) - len(losses)} games")

if profits:
    print(f"Average profit when ahead: {sum(profits) / len(profits):.1f} chips")
if losses:
    print(f"Average loss when behind:  {sum(losses) / len(losses):.1f} chips")