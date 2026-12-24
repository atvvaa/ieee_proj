# Docker Commands

## Run Hello World
`sudo docker run hello-world`
The Docker daemon manages all the images, so when the client requested the docker dameon for hello-world, it first checked the local disks and upon not finding it there, the docker daemon pulled the image from the docker hub. It then created a new container from that image and executed it, and streamed the received output to the Docker client.

## Run Small Web Server
`sudo docker run -d --name web -p 8080:80 nginx`
A container is created from the docker image nginx which is fetched from DockerHub. `-d` ensures that the server is started in the background and it is named "web" using `--name web`. The `-p 8080:80` maps port 8080 of the host to port 80 of the container. 

## Viewing running containers
`sudo docker ps`
Displays all the running containers with the IMAGE, CONTAINER ID and STATUS.

## Viewing all containers
`sudo docker ps -a`
Displays even the stopped containers.

## Stopping a container
`sudo docker stop web`
Stops the container web, but doesn't delete it. It is still visible by `sudo docker ps -a`.

## Deleting container
`sudo docker rm web`
Deletes the container web. Now it is not visible in `sudo docker ps -a`.

## Creating a dockerfile
`printf 'FROM nginx\nCOPY index.html /usr/share/nginx/html/index.html\n' >Dockerfile`
It copies the contents of the index.html file in our directory and overwrites the contents of the exact file in the nginx image with them.

## Building the image
`sudo docker build -t myimage .`
-t gives it a tag (a name) i.e. myimage  and . means that the files and the Dockerfile can be found in the current directory.

### What happens when you change the contents of index.html after building the image?

If you create a new container without rebuilding the image, the page will continue to display the old message since the COPY command we used in the Dockerfile only takes the contents of the index.html file when it was built and hence does not change when index.html is changed. To see the new message, we have to rebuild the image using `sudo docker build -t myimage .` and then create a container and run it.

## Bind mounting
`sudo docker run -d --name myliveimage -p 8080:80 -v "$PWD/index.html":/usr/share/nginx/html/index.html:ro nginx`
It's very similar to the usual docker run command except for a few things. -v means that we are linking index.html file on our device directly to the index.html file in the nginx image. Notice that we are not writing our own dockerfile or building our own image, but rather linking our file to the already existing nginx image. Since the file is being linked and not merely copied, any change to the index.html file on our device will be reflected on the page.

## Docker Compose
Docker compose is used to run multi-service setups which require multiple containers to function. 
`cat> compose.yaml<<'EOF'`
	`services:`
		`web: 
			image: nginx
			ports:
				-"8080:80"
			volumes:
				-./index.html:/usr/share/nginx/html/index.html:ro
		client:
			image: busybox
			command: sh -c "while true; do wget -qO- http://web; sleep 5; done"`
`EOF`
`<<'EOF'` means read the command until you encounter an EOF.
This command creates a compose.yaml file that defines the multi-service (multi-container) application that we are building. The two services in this application are "web" and "client". The web service uses the nginx image, "ports:" corresponds to the `-p` in the -`sudo docker run` command, i.e port 8080 of the host is mapped to port 80 of the container. `volumes:` corresponds to the `-v` in `sudo docker run` command, where index.html on the device is bind-mounted to /usr/share/nginx/html/index.html on the nginx image in read-only (ro). The client service uses the busybox image. `command: ` overrides busybox's default startup command to run the provided command instead. The `while true; do.....done` runs an infinite loop until the container is stopped. `wget` means download the webpage from http://web which is the internal hostname assigned by docker to the web service. `-qO` means the progress bars are silenced and the HTML output is printed directly onto the terminal instead of being put in a file. `sleep 5` means sleep for 5 seconds and then repeat the process. Hence, as long as the client container is running, it will download the contents of the webpage every 5 seconds and output it.

## Starting the Docker Compose
`sudo docker compose up -d`
`-d` again means the processes are run in the background.

## Checking the Status and Running Services
`sudo docker compose ps`
It will display the web and client services, along with their respective images, status etc.

## Checking logs
`sudo docker compose logs client`
It will display the logs of the client service, which is the contents of the webpage printed every 5 seconds.

## Stopping and Removing the Docker Compose
`sudo docker compose down`
Stops and removes the containers and the network between them.
