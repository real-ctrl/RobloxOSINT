import cmd

import APIsHandler
import FileHandler

from pyvis.network import Network
import networkx as nx

import concurrent.futures

def parse(arg) -> list[str]:
    args = arg.split(" ")

    return args

class App(cmd.Cmd):
    intro = 'Sigma skibidi\n'
    prompt = '> '
    module = None
    options = {}

    def create_options(self, option, value=None, required=False):
        self.options[option] = {
            "value": value, 
            "required":required
            }

    def update_options(self, option, value=None, required=False):
        if self.options.get(option) is None:
            self.create_options(option, value, required)

    def clear_options(self, exceptions):
        for option in self.options.keys():
            if option in exceptions:
                continue
            else:
                del self.options[option]

    def do_use(self, args):
        args = parse(args)
        module = args[0]

        match module:
            case "fetch":
                self.module = "fetch"
                
                self.update_options("TARGET", None, True)
                self.update_options("DEPTH", 1, True)
                self.update_options("UPDATE", None, False)
                self.clear_options(["TARGET", "UPDATE", "DEPTH"])
            case "relationship":
                self.module = "relationship"
                
                self.update_options("TARGET", None, True)
                self.clear_options(["TARGET"])
            case _:
                print("Invalid module")

    def do_run(self, args):

        match self.module:
            case "fetch":
                # fetch algorithm
                # validation
                target = self.options["TARGET"]["value"]
                depth = int(self.options["DEPTH"]["value"])
                update = self.options["UPDATE"]["value"]

                # vars
                fetched = []
                targets = [target]
                next_targets = []

                current_depth = depth

                while current_depth > 0:
                    while len(targets) > 0:
                        print(f"DEPTH: {current_depth}/{depth}")
                        print(f"FRIENDS LEFT: {len(targets)}")
                        print(f"NEXT DEPTH: {len(next_targets)}")

                        current_target = targets.pop(0)

                        if current_target in fetched:
                            continue
                        else:
                            fetched.append(current_target)

                        friends_ids = APIsHandler.get_friend_ids(current_target)
                        
                        FileHandler.save_friend_list(current_target, friends_ids)
                        
                        if current_depth - 1 > 0:
                            next_targets += friends_ids

                        # input()

                    current_depth -= 1
                    targets = next_targets
                    next_targets = []
                    
            case "relationship":
                target = int(self.options["TARGET"]["value"])

                network = Network(notebook=False)

                target = target
                target_friends = set(FileHandler.load_friends_list(target))

                # Add friends as node
                G_friends = nx.Graph()
                for friend in target_friends:
                    G_friends.add_node(friend)

                # add edges for friends
                for friend in target_friends:
                    other_friends = FileHandler.load_friends_list(friend)
                    for other_friend in other_friends:
                        if other_friend in target_friends and friend != other_friend:
                            G_friends.add_edge(friend, other_friend)

                # remove individuals
                G_friends.remove_nodes_from(list(nx.isolates(G_friends)))

                # Community detection
                communities = nx.community.louvain_communities(G_friends)
                for group_id, community in enumerate(communities):
                    for node in community:
                        G_friends.nodes[node]['group'] = group_id

                active_user_ids = list(G_friends.nodes())

                # Fetch metadata in parallel
                with concurrent.futures.ThreadPoolExecutor() as executor:
                    future_details = executor.submit(APIsHandler.get_user_details, active_user_ids)
                    future_avatars = executor.submit(APIsHandler.get_avatar_headshots, active_user_ids)
                    
                    user_details = future_details.result()
                    avatar_urls = future_avatars.result()

                # Assign Pyvis properties to each node
                for node in G_friends.nodes():
                    details = user_details.get(node, {})
                    display_name = details.get('displayName', str(node))
                    username = details.get('name', '')
                    img_url = avatar_urls.get(node, '')

                    # 1. Label displayed under/on the node
                    G_friends.nodes[node]['label'] = display_name
                    
                    # 2. Tooltip displayed on mouse hover
                    G_friends.nodes[node]['title'] = f"@{username}\nID: {node}"
                    
                    # 3. Custom Image configuration
                    if img_url:
                        G_friends.nodes[node]['shape'] = 'image'  # Set shape to image
                        G_friends.nodes[node]['image'] = img_url  # Image URL

                net = Network(height="750px", width="100%", cdn_resources='remote')
                net.from_nx(G_friends)

                # Increase node size so avatar photos are clear
                for node in net.nodes:
                    node['size'] = 25

                net.force_atlas_2based(
                    gravity=-30,
                    central_gravity=0.005,
                    spring_length=80,
                    spring_strength=0.05
                )

                net.write_html(f"Result/{target}.html")
                
                
            case _:
                print("No module selected")

    def do_set(self, args):
        args = parse(args)

        option = args[0].upper()
        value = args[1]

        if self.options.get(option) is None:
            return

        self.options[option]["value"] = value

    def do_reset(self, args):
        args = parse(args)

        options = args

        if len(options) == 1 and options[0] == "all":
            for option in self.options.keys():
                del self.options[options]
        else:
            for option in options:
                option = option.upper()
                if self.options.get(option) is None:
                    continue
                else:
                    del self.options[option]

    def do_show(self, args):
        args = parse(args)

        options = args

        print("OPTION(S)        VALUE")

        if len(options) == 1 and options[0] == "all":
            for option in self.options.keys():
                print(f"{option}{"*" if self.options[option]["required"] else " "}        {self.options[option]["value"]}")
        else:
            for option in options:
                option = option.upper()

                if self.options.get(option) is None:
                    continue
                else:
                    print(f"{option}{"*" if self.options[option]["required"] else " "}        {self.options[option]["value"]}")


if __name__ == '__main__':
    App().cmdloop()